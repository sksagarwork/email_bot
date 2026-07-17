import csv, smtplib, time, os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SENDER = 'sk.sagar.work@gmail.com'
BATCH_SIZE = 15
LOG_FILE = 'sent_daily.log'
BAD_DOMAINS = {'yelp','angi','bbb','yellowpages','manta','chamberofcommerce','forbes','consumeraffairs','statesman','expertise','bing','homeguide','find-open','plumbersup','reddit','indeed','bestpickreports','facebook','twitter','instagram','linkedin','youtube','google.com','angieslist','porch','thumbtack'}

APP_PASSWORD = os.environ.get('GMAIL_PASS')
if not APP_PASSWORD:
    print('❌ GMAIL_PASS not set')
    exit()

sent = set()
if os.path.exists(LOG_FILE):
    with open(LOG_FILE) as f:
        sent = set(line.strip() for line in f)

# If no leads, scrape fresh
if not os.path.exists('master_leads.csv'):
    print('📊 Scraping fresh leads...')
    from ddgs import DDGS
    from urllib.parse import urlparse
    cities = ['dallas tx','houston tx','san antonio tx','phoenix az','los angeles ca']
    trades = ['plumbing','hvac contractor','electrician','roofing','water well drilling']
    seen=set(); leads=[]
    for city in cities:
        for trade in trades:
            try:
                for r in DDGS().text(f'{trade} {city}', max_results=6):
                    url=r['href']
                    if not url.startswith('http'): continue
                    domain=urlparse(url).netloc.replace('www.','')
                    if domain in seen or any(b in domain for b in BAD_DOMAINS): continue
                    seen.add(domain)
                    leads.append([domain, url, f'info@{domain}'])
                    time.sleep(0.3)
            except: pass
    with open('master_leads.csv','w') as f:
        writer = csv.writer(f)
        writer.writerow(['Domain','Website','Email(s)'])
        writer.writerows(leads)
    print(f'✅ Scraped {len(leads)} fresh leads')

leads = []
with open('master_leads.csv') as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        domain = row[0].replace('www.', '')
        if domain in sent or any(b in domain for b in BAD_DOMAINS):
            continue
        leads.append(row)

if not leads:
    print(f'✅ All leads sent at {time.ctime()}')
    exit()

batch = leads[:BATCH_SIZE]
print(f'📬 Sending {len(batch)} at {time.ctime()}...')

try:
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(SENDER, APP_PASSWORD)
except Exception as e:
    print(f'❌ Login failed: {e}')
    exit()

SUBJECT = 'Quick question about your website'
BODY = '''Hi team,

I noticed your site could generate more local service calls with a small tweak. I fixed this for another plumbing company and got them 15 extra leads in 7 days.

Can I send you a 2‑min Loom video showing exactly what I'd change?

Let me know,
Sagar'''

sent_count = 0
for domain, url, emails in batch:
    to_list = [f'info@{domain}']
    for to_email in to_list[:3]:
        try:
            msg = MIMEMultipart()
            msg['From'] = SENDER
            msg['To'] = to_email
            msg['Subject'] = SUBJECT
            msg.attach(MIMEText(BODY, 'plain'))
            server.send_message(msg)
            sent_count += 1
            print(f'   ✅ {to_email}')
            time.sleep(0.4)
        except Exception as e:
            print(f'   ❌ {to_email}: {str(e)[:35]}')
server.quit()

with open(LOG_FILE, 'a') as f:
    for row in batch:
        f.write(row[0].replace('www.', '') + '\n')

print(f'\n✅ Sent {sent_count} emails. Total: {len(sent)+len(batch)} domains')
