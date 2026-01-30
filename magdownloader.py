import os
import time
import json
import requests
import img2pdf
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.desired_capabilities import DesiredCapabilities
from webdriver_manager.chrome import ChromeDriverManager

# ================= 配置区域 =================
# 输出文件夹名称
OUTPUT_DIR = "downloaded_pages"
# 最终PDF文件名
PDF_NAME = "Result_Magazine.pdf"
# ===========================================

def init_driver():
    """初始化带性能日志功能的Chrome浏览器 (适配Selenium 4.10+版本)"""
    options = Options()
    options.add_argument('--ignore-certificate-errors')
    
    # --- 新版写法：通过 options 配置性能日志 ---
    # 开启性能日志 (Performance Logging)
    options.set_capability('goog:loggingPrefs', {'performance': 'ALL'})
    # ----------------------------------------
    
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
        # 注意：这里删除了原来的 desired_capabilities=caps 参数
    )
    return driver

def get_image_urls(driver):
    """从浏览器的性能日志中提取图片URL"""
    image_urls = []
    logs = driver.get_log('performance')
    
    for entry in logs:
        message = json.loads(entry['message'])['message']
        if message['method'] == 'Network.requestWillBeSent':
            url = message['params']['request']['url']
            # 过滤条件：根据您提供的截图，链接包含 .jpg 且包含 sign 参数
            if '.jpg' in url and 'sign=' in url:
                if url not in image_urls:
                    image_urls.append(url)
    return image_urls

def download_images(urls, folder):
    """下载图片并返回成功下载的文件路径列表"""
    if not os.path.exists(folder):
        os.makedirs(folder)
    
    downloaded_files = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    print(f"检测到 {len(urls)} 个图片链接，开始下载...")

    for i, url in enumerate(urls):
        # 格式化文件名：01.jpg, 02.jpg... 保证合并顺序
        file_name = f"{i+1:03d}.jpg" 
        file_path = os.path.join(folder, file_name)
        
        try:
            # 使用 requests 替代 IDM，方便控制流程
            response = requests.get(url, headers=headers, stream=True)
            if response.status_code == 200:
                with open(file_path, 'wb') as f:
                    for chunk in response.iter_content(1024):
                        f.write(chunk)
                downloaded_files.append(file_path)
                print(f"[√] 已下载: {file_name}")
            else:
                print(f"[x] 下载失败 (状态码 {response.status_code}): {url}")
        except Exception as e:
            print(f"[!] 下载出错: {e}")
            
    return downloaded_files

def merge_to_pdf(image_files, output_pdf):
    """将图片合并为PDF"""
    if not image_files:
        print("没有下载到图片，无法合并。")
        return

    print("正在合并 PDF...")
    try:
        # img2pdf 直接将图片流封装，不重编码，速度极快且无损
        with open(output_pdf, "wb") as f:
            f.write(img2pdf.convert(image_files))
        print(f"★ 成功！文件已保存为: {output_pdf}")
    except Exception as e:
        print(f"合并失败: {e}")

def main():
    target_url = input("请输入小鹅通/电子书的网址: ").strip()
    
    driver = init_driver()
    driver.get(target_url)
    
    print("\n" + "="*50)
    print("【操作指引】")
    print("1. 浏览器已打开，请先手动登录（如果需要）。")
    print("2. 登录后，请从第一页【快速翻页】直到最后一页。")
    print("   (原理：只有翻到的页面，浏览器才会去加载图片链接)")
    print("3. 翻完后，请回到这里按下【回车键】。")
    print("="*50 + "\n")
    
    input("翻阅完毕后，请按回车键开始抓取下载...")
    
    # 1. 抓取链接
    print("正在扫描网络日志...")
    urls = get_image_urls(driver)
    
    # 去重并保持顺序（简单的去重，如果日志里顺序是乱的，可能需要二次排序）
    # 通常浏览器请求的顺序就是翻页的顺序
    unique_urls = []
    seen = set()
    for url in urls:
        if url not in seen:
            unique_urls.append(url)
            seen.add(url)
    
    if not unique_urls:
        print("未检测到图片链接！请确认您是否在浏览器中翻阅了页面。")
        driver.quit()
        return

    # 2. 下载图片
    files = download_images(unique_urls, OUTPUT_DIR)
    
    # 3. 合并PDF
    if files:
        merge_to_pdf(files, PDF_NAME)
        
        # 4. (可选) 清理临时图片
        # for f in files: os.remove(f)
        # os.rmdir(OUTPUT_DIR)
        # print("临时文件已清理。")
    
    driver.quit()

if __name__ == "__main__":
    main()