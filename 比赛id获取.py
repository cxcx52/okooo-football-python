import requests
from bs4 import BeautifulSoup

def crawl_okooo_match_ids():
    # 1. 设置保存路径
    save_path = r"C:\Users\72880\Desktop\Ultra\match_ids.txt"
    
    # 目标网址模板
    base_url = "https://www.okooo.com/soccer/league/8/schedule/110140/1-36-{}/"
    
    # 你的专属浏览器 Cookie
    COOKIES_STR = "IMUserID=34556226; _ga=GA1.1.1828569359.1777682574; LastUrl=; acw_tc=76b20f6a17776825742858242e2daf29834d8ef1c06c53d28ab02dcd9aff6b; pm=; IMUserName=%E5%9F%83%E8%AF%BA355299; PHPSESSID=de813b1c2fb4faf1f4a35ecb2f72b0d896c5bcab; M_UserName=%22%5Cu57c3%5Cu8bfa355299%22; M_UserID=34556226; M_Ukey=6cadd60d261f6b6cbc4e98b60ea745c6; OkAutoUuid=62a924d54c8a31728a3b1f266ef7072d; _ga_B3LCXP8H9E=GS2.1.s1777682574$o1$g1$t1777682592$j42$l1$h1166349092; OkMsIndex=8; OKSID=de813b1c2fb4faf1f4a35ecb2f72b0d896c5bcab"
    
    session = requests.Session()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Cookie": COOKIES_STR,
        "Referer": "https://www.okooo.com/soccer/league/17/schedule/110141/" 
    }
    session.headers.update(headers)

    print(f"程序启动，将以单行模式追加保存至: {save_path}")

    # 遍历 1 到 38 轮
    for round_num in range(1, 39):
        url = base_url.format(round_num)
        print(f"正在抓取第 {round_num} 轮...", end="")
        
        try:
            response = session.get(url, timeout=10)
            response.raise_for_status() 
            
            soup = BeautifulSoup(response.text, 'html.parser')
            match_rows = soup.find_all('tr', attrs={'matchid': True})
            round_ids = [row['matchid'] for row in match_rows]
            
            if round_ids:
                # 🌟 关键改动：遍历这轮的所有ID，一个ID写一行
                with open(save_path, "a", encoding="utf-8") as f:
                    for match_id in round_ids:
                        f.write(f"{match_id}\n")
                
                print(f" -> 成功获取 {len(round_ids)} 个ID并分行写入")
            else:
                print(f" -> 未发现数据")
            
            # 更新 Referer 模拟点击翻页
            session.headers.update({"Referer": url})
            
        except Exception as e:
            print(f" -> 抓取失败: {e}")

    print("\n任务结束。请去桌面 Ultra 文件夹查看 match_ids.txt")

if __name__ == "__main__":
    crawl_okooo_match_ids()