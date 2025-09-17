from flask import Flask, render_template, jsonify
import pandas as pd
import requests
import plotly.express as px
import pytz
from datetime import datetime

app = Flask(__name__)

# ThingSpeak settings
CHANNEL_ID = '2850551'
READ_API_KEY = 'B3PZCWWK9I3Q3163'
LOCAL_TIMEZONE = 'Asia/Kolkata'

def fetch_data():
    """Fetches data from ThingSpeak and processes it into a DataFrame."""
    url = f'https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?api_key={READ_API_KEY}&results=100'
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json()
        if 'feeds' in data and data['feeds']:
            df = pd.DataFrame(data['feeds'])
            df['created_at'] = pd.to_datetime(df['created_at'], utc=True)  # Ensure UTC timestamps
            df['Voltage'] = pd.to_numeric(df['field1'], errors='coerce')
            df['Current'] = pd.to_numeric(df['field2'], errors='coerce')
            df['Power'] = pd.to_numeric(df['field3'], errors='coerce')
            df['Energy'] = pd.to_numeric(df['field4'], errors='coerce')
            df = df.dropna()

            # Convert to local timezone
            local_tz = pytz.timezone(LOCAL_TIMEZONE)
            df['created_at'] = df['created_at'].dt.tz_convert(local_tz)  # Convert to local time
            
            return df
    return pd.DataFrame()

def generate_graphs(data):
    """Generates Plotly graphs."""
    graphs = {}
    if not data.empty:
        for metric in ['Voltage', 'Current', 'Power', 'Energy']:
            fig = px.line(data, x='created_at', y=metric, title=f'{metric} over Time')
            graphs[metric] = fig.to_html(full_html=False)
    return graphs

@app.route('/')
def index():
    """Renders the dashboard with the latest IoT data and correct local time."""
    data = fetch_data()
    graphs = generate_graphs(data)  # Generate graphs for main page
    local_tz = pytz.timezone(LOCAL_TIMEZONE)
    current_time = datetime.now(local_tz).strftime('%Y-%m-%d %H:%M:%S IST')  # Get real-time local time

    return render_template('index.html', last_updated=current_time, graphs=graphs)

@app.route('/data')
def get_data():
    """API endpoint to return the latest data in JSON format."""
    data = fetch_data()
    local_tz = pytz.timezone(LOCAL_TIMEZONE)
    current_time = datetime.now(local_tz).strftime('%Y-%m-%d %H:%M:%S')

    if not data.empty:
        latest_data = data.iloc[-1].to_dict()
        latest_data['created_at'] = current_time  # Use real-time local time
        return jsonify(latest_data)
    return jsonify({'error': 'No data available'})

if __name__ == '__main__':
    app.run(debug=True)