import os
import requests
from bs4 import BeautifulSoup
import re, csv, time, random, urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================= 强制代理粉碎机 =================
os.environ['http_proxy'] = ''
os.environ['https_proxy'] = ''
os.environ['NO_PROXY'] = '*'

# ================= 配置区 =================
# 【核心】务必使用最新鲜的 Cookie
COOKIES_STR = "OKSID=e38ec19eabe3dc608ff4f40e8868dac2288d2d7a; IMUserName=%E5%9F%83%E8%AF%BA355299; acw_tc=76b20f7117777737088387443e212cafc14e3e9eb9d90950b12a04763d755c; LastUrl=; PHPSESSID=e38ec19eabe3dc608ff4f40e8868dac2288d2d7a; pm=; IMUserID=34556226; _ga=GA1.1.1074747224.1777773709; M_UserName=%22%5Cu57c3%5Cu8bfa355299%22; M_UserID=34556226; M_Ukey=6cadd60d261f6b6cbc4e98b60ea745c6; OkAutoUuid=50b8d0d2979fdc3b6d4cde097ea58696; OkMsIndex=8; _ga_B3LCXP8H9E=GS2.1.s1777773708$o1$g1$t1777773724$j44$l1$h1934091186"
COMPANIES = {
    "WH": 14, "B365": 27, "IW": 43, "1XBET": 744, 
    "BF": 19, "SBO": 280, "188BET": 322, "SABA": 220, "PIN": 50
}

TARGET_HOURS = [48, 36, 24, 12, 6, 3, 2, 1, 0.5, 0.25, 0.1]
TIME_LABELS = ["opening", "48h", "36h", "24h", "12h", "6h", "3h", "2h", "1h", "0.5h", "0.25h", "0.1h", "closing"]

INPUT_FILE = r"C:\Users\72880\Desktop\Ultra\match_ids.txt"
OUTPUT_FILE = r"C:\Users\72880\Desktop\Ultra\match_data_final_matrix.csv"

# ================= 全局持久化会话 =================
global_cookie = COOKIES_STR.encode('utf-8', 'ignore').decode('latin-1', 'ignore')
session = requests.Session()
session.verify = False
session.trust_env = False 
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Cookie": global_cookie
})

# ================= 核心逻辑 =================

def get_smart_text(res):
    content_lower = res.content[:2000].lower()
    if b'utf-8' in content_lower or 'utf-8' in res.headers.get('Content-Type', '').lower():
        res.encoding = 'utf-8'
    else:
        res.encoding = 'gb18030'
    return res.text

def parse_time_to_hours(time_str):
    if "终" in time_str: return 0.0
    if "初" in time_str: return 9999.0
    m_h = re.search(r'赛前(\d+)(?:小时|时)(?:(\d+)分)?', time_str)
    if m_h: 
        hours = int(m_h.group(1))
        minutes = int(m_h.group(2)) if m_h.group(2) else 0
        return hours + (minutes / 60.0)
    m_m = re.search(r'赛前(\d+)分', time_str)
    if m_m: return int(m_m.group(1)) / 60.0
    return 0.0

def extract_table_data(html_text):
    soup = BeautifulSoup(html_text, 'html.parser')
    rows = soup.find_all('tr')
    data_list = []
    
    for row in rows:
        cols = row.find_all('td')
        if len(cols) < 5 or "时间" in row.text: continue
        
        t_txt = cols[1].get_text(strip=True)
        if any(k in t_txt for k in ["赛前", "初", "终"]):
            h = parse_time_to_hours(t_txt)
            
            v_list = []
            for c in cols[2:5]:
                raw_text = c.get_text(strip=True)
                clean_text = re.sub(r'[↑↓\s]', '', raw_text) 
                v_list.append(clean_text)
                
            if len(v_list) == 3 and all(v for v in v_list):
                data_list.append({"h": h, "v": "|".join(v_list)})
    return data_list

def handle_waf_interception():
    global global_cookie
    print("\n" + "!"*60)
    print("🚨 [警报] 触发异常拦截！脚本已自动挂起！")
    print("👉 请立即操作：")
    print("   1. 手机开启【飞行模式】3秒后再关闭，强制换本机 IP。")
    print("   2. (必须) 去浏览器重新复制新 Cookie。")
    print("!"*60)
    print('\a') # 响铃报警
    
    new_cookie = input("\n请粘贴新 Cookie (直接按回车则只换IP继续): ")
    if new_cookie.strip():
        global_cookie = new_cookie.strip().encode('utf-8', 'ignore').decode('latin-1', 'ignore')
        session.headers.update({"Cookie": global_cookie})
        print("[*] Cookie 已成功更新，正在恢复抓取...")
    
    time.sleep(2)

def fetch_with_retry(url, referer, c_name, m_type):
    max_local_retry = 5 
    attempt = 0
    
    while attempt < max_local_retry:
        attempt += 1
        session.headers.update({"Referer": referer})
        
        try:
            # 随机休眠防封
            time.sleep(random.uniform(2.5, 4.0)) 
            res = session.get(url, timeout=(10, 20), verify=False)
            html_text = get_smart_text(res)
            
            # --- 核心改进 1：顶级反爬雷达 (已加入 aliyun_waf 识别) ---
            waf_keywords = ["验证码", "安全中心", "Forbidden", "Access Denied", "您的访问速度过快", "aliyun_waf"]
            if any(k in html_text for k in waf_keywords) or len(html_text) < 500:
                print(f"\n       [!] {c_name}_{m_type} 触发反爬策略，准备人工接管 (尝试 {attempt})...")
                # 打印出触发的 WAF 特征，方便你确认是不是被封了
                print(f"           [WAF 特征]: {html_text[:100].strip()}")
                handle_waf_interception()
                continue

            # --- 核心改进 2：正常数据解析 ---
            data = extract_table_data(html_text)
            if data:
                return data 
                
            # --- 核心改进 3：精准识别“真·无数据”页面 ---
            # 有些机构真的没开盘口，避免死循环
            none_data_keywords = ["盘口变化表", "更新", "暂无数据", "没有相关记录"]
            if any(k in html_text for k in none_data_keywords):
                return [] 
            
            # --- 核心改进 4：未知结构异常诊断 ---
            # 既不是拦截，也没数据，打印出来看看服务器发了什么鬼东西
            snippet = html_text.replace('\n', '').replace('\r', '')[:100]
            print(f"\n       [?] {c_name}_{m_type} 响应结构异常 (尝试 {attempt})")
            print(f"           [DEBUG内容]: {snippet}")
            
            if attempt >= 3:
                print(f"       [!] {c_name} 页面结构持续异常，可能是 ID 对应页面已变更或已关闭。")

            time.sleep(3.0)
                
        except Exception as e:
            # 捕获 requests 的断网、超时报错
            print(f"\n       [📶 网络波动] {c_name} 物理访问失败: {str(e)[:40]}")
            time.sleep(8.0) 
            
    # 逃生门：超过5次直接跳过，保护主线程
    print(f"\n       [Skipped] {c_name} 连续 {max_local_retry} 次抓取失败，已强制跳过。")
    return None

def process_match(match_id, all_fieldnames):
    try:
        results = {
            "match_id": match_id,
            "home_team": "N/A", "away_team": "N/A",
            "home_score": "N/A", "away_score": "N/A"
        }
        
        print(f"\n[*] 正在收割比赛: {match_id}")
        
        main_odds_url = f"https://www.okooo.com/soccer/match/{match_id}/odds/"
        session.headers.update({"Referer": "https://www.okooo.com/"})
        try:
            res_main = session.get(main_odds_url, timeout=15)
            html_main = get_smart_text(res_main)
            soup_main = BeautifulSoup(html_main, 'html.parser')
            
            teams = soup_main.find_all('div', class_=re.compile(r'jsTeamName'))
            if len(teams) >= 2:
                results['home_team'] = re.sub(r'[【】\[\]]', '', teams[0].get_text(strip=True))
                results['away_team'] = re.sub(r'[【】\[\]]', '', teams[1].get_text(strip=True))
                
            vs_div = soup_main.find('div', class_='vs')
            if vs_div:
                scores = [t.strip() for t in vs_div.stripped_strings if t.strip().isdigit()]
                if len(scores) >= 2:
                    results['home_score'], results['away_score'] = scores[0], scores[1]
                    
            print(f"  -> 基本面锁定: {results['home_team']} {results['home_score']}-{results['away_score']} {results['away_team']}")
        except Exception as e:
            print(f"  -> 获取基本面失败: {e}")
            
        time.sleep(random.uniform(1.5, 2.5))
        
        for c_name, c_id in COMPANIES.items():
            print(f"  -> 扫荡机构: {c_name}")
            odds_url = f"https://www.okooo.com/soccer/match/{match_id}/odds/change/{c_id}/"
            raw_odds = fetch_with_retry(odds_url, main_odds_url, c_name, "odds")
            
            ah_url = f"https://www.okooo.com/soccer/match/{match_id}/ah/change/{c_id}/"
            raw_ah = fetch_with_retry(ah_url, odds_url, c_name, "ah")
            
            ou_url = f"https://www.okooo.com/soccer/match/{match_id}/overunder/change/{c_id}/"
            raw_ou = fetch_with_retry(ou_url, ah_url, c_name, "overunder")
            
            for m_type, raw_data in zip(["odds", "ah", "overunder"], [raw_odds, raw_ah, raw_ou]):
                prefix = f"{c_name}_{m_type}"
                for t in TIME_LABELS:
                    results[f"{prefix}_{t}"] = "N/A"
                
                if raw_data:
                    results[f"{prefix}_closing"] = raw_data[0]['v'] 
                    results[f"{prefix}_opening"] = raw_data[-1]['v'] 
                    for target in TARGET_HOURS:
                        val = "N/A"
                        for item in reversed(raw_data):
                            if item['h'] >= target: val = item['v']
                            else: break
                        str_target = f"{int(target)}h" if target == int(target) else f"{target}h"
                        results[f"{prefix}_{str_target}"] = val
                # 【核心修改点 2】: 给出明确的数据缺失原因
                elif raw_data is None:
                    print(f"      [❌ 数据缺失] {c_name}_{m_type} 抓取彻底失败，本项已记为 N/A。")
                else:
                    print(f"      [⚠️ 机构未开盘] {c_name} 暂未开出 {m_type} 盘口。")
            # ================= 新增：爬完一家机构后，喘口气 =================
            company_sleep = random.uniform(1.5, 3.0) 
            print(f"      [~] 机构间隙休眠 {company_sleep:.1f} 秒...")
            time.sleep(company_sleep)

        try:
            with open(OUTPUT_FILE, "a", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=all_fieldnames)
                writer.writerow(results)
            print(f"[SUCCESS] {match_id} 收割完成，数据已落盘！")
        except PermissionError:
            print(f"\n[🚨 致命错误] 写入失败！请立刻关闭 Excel 或 WPS 中正在打开的数据集文件！")
            
        sleep_time = random.uniform(14.0,16.0)
        print(f"[Zzz] 伪装休眠 {sleep_time:.1f} 秒...")
        time.sleep(sleep_time)
        
    except Exception as e:
        print(f"\n[🚨 程序崩溃] 比赛 {match_id} 发生未知错误: {e}")

if __name__ == "__main__":
    try:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            MATCH_ID_LIST = [line.strip() for line in f if line.strip()]
        print(f"[*] 成功装载 {len(MATCH_ID_LIST)} 场比赛 ID！")
    except FileNotFoundError:
        print(f"[X] 找不到 {INPUT_FILE}，请检查路径！")
        exit()

    all_fieldnames = ["match_id", "home_team", "away_team", "home_score", "away_score"]
    for cn in COMPANIES.keys():
        for mt in ["odds", "ah", "overunder"]:
            for tl in TIME_LABELS:
                all_fieldnames.append(f"{cn}_{mt}_{tl}")

    file_exists = os.path.isfile(OUTPUT_FILE)
    with open(OUTPUT_FILE, "a" if file_exists else "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=all_fieldnames)
        if not file_exists:
            writer.writeheader()

    print(f"\n--- 单线程稳健版收割引擎启动，共 {len(MATCH_ID_LIST)} 场比赛 ---")
    
    for index, match_id in enumerate(MATCH_ID_LIST):
        print(f"\n--- 进度: {index + 1}/{len(MATCH_ID_LIST)} ---")
        process_match(match_id, all_fieldnames)
        
    print("\n[FINISH] 任务全部完成！")