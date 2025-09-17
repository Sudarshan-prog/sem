from flask import Flask, render_template, jsonify
import pandas as pd
import requests
import plotly.express as px
import pytz
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

app = Flask(__name__)

app.secret_key = "supersecretkey"  # change to env var in production
app.config["SESSION_TYPE"] = "filesystem"
Session(app)
bcrypt.init_app(app)

# ThingSpeak settings
CHANNEL_ID = '3039107'
READ_API_KEY = 'Y2A4MR7LI2RPF2TL'
LOCAL_TIMEZONE = 'Asia/Kolkata'

# Email settings
SMTP_SERVER = 'smtp.gmail.com'  # Use your SMTP server
SMTP_PORT = 587  # Common port for TLS
EMAIL_ADDRESS = 'epicvisionsan@gmail.com'  # Sender email
EMAIL_PASSWORD = 'vkwq fmla xiuy nujn'  # App password (if using Gmail)
ALERT_EMAIL = '@gmail.com'  # Recipient email


def send_alert_email(voltage):
    """Sends an email alert if voltage is out of range."""
    subject = "Voltage Alert: Abnormal Reading Detected"
    body = (
        f"Warning! The voltage has gone out of safe limits.\n\n"
        f"Current Voltage: {voltage}V\n"
        f"Safe Range: 230V - 250V\n\n"
        f"Please check the system immediately."
    )

    msg = MIMEMultipart()
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = ALERT_EMAIL
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.sendmail(EMAIL_ADDRESS, ALERT_EMAIL, msg.as_string())
        server.quit()
        print("✅ Alert email sent successfully!")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")


def fetch_data():
    """Fetches data from ThingSpeak and processes it into a DataFrame."""
    url = f'https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?api_key={READ_API_KEY}&results=100'
    response = requests.get(url)

    if response.status_code == 200:
        data = response.json()
        if 'feeds' in data and data['feeds']:
            df = pd.DataFrame(data['feeds'])
            df['created_at'] = pd.to_datetime(df['created_at'], utc=True)
            df['Voltage'] = pd.to_numeric(df['field1'], errors='coerce')
            df['Current'] = pd.to_numeric(df['field2'], errors='coerce')
            df['Power'] = pd.to_numeric(df['field3'], errors='coerce')
            df['Energy'] = pd.to_numeric(df['field4'], errors='coerce')

            # drop only rows where all values are NaN (keep partial data if available)
            df = df.dropna(how="all", subset=['Voltage', 'Current', 'Power', 'Energy'])

            if df.empty:
                print("⚠️ No valid data available from ThingSpeak")
                return pd.DataFrame()

            # Convert to local timezone
            local_tz = pytz.timezone(LOCAL_TIMEZONE)
            df['created_at'] = df['created_at'].dt.tz_convert(local_tz)

            # Voltage alert check
            latest_voltage = df.iloc[-1]['Voltage']
            if pd.notna(latest_voltage) and (latest_voltage < 200 or latest_voltage > 230):
                send_alert_email(latest_voltage)

            return df

    print("⚠️ Failed to fetch data or no feeds found")
    return pd.DataFrame()


def generate_graphs(data):
    """Generates Plotly graphs."""
    graphs = {}
    if not data.empty:
        for metric in ['Voltage', 'Current', 'Power', 'Energy']:
            if metric in data.columns:
                fig = px.line(data, x='created_at', y=metric, title=f'{metric} over Time')
                graphs[metric] = fig.to_html(full_html=False)
    return graphs


@app.route('/')
def index():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    else:
        """Renders the dashboard with the latest IoT data and correct local time."""
        data = fetch_data()
        graphs = generate_graphs(data)
        local_tz = pytz.timezone(LOCAL_TIMEZONE)
        current_time = datetime.now(local_tz).strftime('%Y-%m-%d %H:%M:%S IST')

        return render_template('index.html', last_updated=current_time, graphs=graphs)


@app.route('/data')
def get_data():
    """API endpoint to return the latest data in JSON format."""
    data = fetch_data()
    local_tz = pytz.timezone(LOCAL_TIMEZONE)
    current_time = datetime.now(local_tz).strftime('%Y-%m-%d %H:%M:%S')

    if not data.empty:
        latest_data = data.iloc[-1].to_dict()
        latest_data['created_at'] = current_time
        return jsonify(latest_data)

    return jsonify({'error': 'No data available'})


if __name__ == '__main__':
    app.run(debug=True)

