import csv, smtplib, time, os, datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

SENDER = 'sk.sagar.work@gmail.com'
LOG_FILE = 'sent_daily.log'
REPLY_LOG = 'replies.log'
BAD_DOMAINS = {'yelp','angi','bbb','yellowpages','manta','chamberofcommerce','forbes','consumeraffairs','statesman','expertise','bing','homeguide','find-open','plumbersup','reddit','indeed','bestpickreports','facebook','twitter','instagram','linkedin','youtube','google.com','angieslist','porch','thumbtack'}

APP_PASSWORD = os.environ.get('GMAIL_PASS')
if not APP_PASSWORD:
    print('❌ GMAIL_PASS not set')
    exit()

# Load list of domains that replied
replied_domains = set()
if os.path.exists(REPLY_LOG):
    with open(REPLY_LOG) as f:
        for line in f:
            # Extract domain from sender line (format: "Name <info@domain.com>")
            if '@' in line:
                parts = line.split('@')
                if len(parts) > 1:
                    domain = parts[1].split('>')[0].strip()
                    replied_domains.add(domain)

# Load sent domains with dates (if available)
sent_domains = {}
if os.path.exists(LOG_FILE):
    with open(LOG_FILE) as f:
        for line in f:
            domain = line.strip()
            sent_domains[domain] = datetime.datetime.now() - datetime.timedelta(days=3)  # approx 3 days ago

# Load leads to get email addresses
leads = {}
with open('master_leads.csv') as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        domain = row[0].replace('www.', '')
        leads[domain] = row[2] if len(row) > 2 else f'info@{domain}'

# Find domains sent 3+ days ago and not replied
now = datetime.datetime.now()
targets = []
for domain, sent_time in sent_domains.items():
    if domain in replied_domains:
        continue
    if (now - sent_time).days >= 3:
        targets.append(domain)

if not targets:
    print(f'✅ No follow‑ups needed at {time.ctime()}')
    exit()

print(f'📬 Sending follow‑ups to {len(targets)} domains...')

try:
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login(SENDER, APP_PASSWORD)
except Exception as e:
    print(f'❌ Login failed: {e}')
    exit()

SUBJECT = 'Following up about your website'
BODY = '''Hi again,

Just checking in – did you have a chance to think about that quick website tweak I mentioned?

I've helped a few other companies in your area get more calls with this simple fix. No pressure, but I wanted to follow up in case you missed my first email.

Let me know if you'd like to see the 2‑min video.

Sagar'''

sent_count = 0
for domain in targets:
    to_email = leads.get(domain, f'info@{domain}')
    # Use only the first email from the list
    if ', ' in to_email:
        to_email = to_email.split(', ')[0]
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
print(f'\n✅ Sent {sent_count} follow‑up emails.')
