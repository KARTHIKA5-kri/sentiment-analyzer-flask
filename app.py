import os
from flask import Flask, request, jsonify, render_template_string
from textblob import TextBlob
import pandas as pd
import io

app = Flask(__name__)

MOCK_DATA = {
    "wireless headphones": [
        {"review": "Amazing sound quality and great battery life! Highly recommend.", "rating": 5, "date": "2026-06-01"},
        {"review": "Decent for the price, but the ear cups are a bit tight.", "rating": 3, "date": "2026-06-02"},
        {"review": "Stopped working after two weeks. Very disappointed.", "rating": 1, "date": "2026-06-03"},
        {"review": "Good noise cancellation, looks very stylish.", "rating": 4, "date": "2026-06-04"},
        {"review": "Average product, nothing special.", "rating": 3, "date": "2026-06-05"},
        {"review": "Best headphones under 5k. Love it!", "rating": 5, "date": "2026-06-06"}
    ],
    "smartphone": [
        {"review": "The camera is absolutely stunning. Blown away!", "rating": 5, "date": "2026-06-01"},
        {"review": "Battery drains too fast under heavy gaming.", "rating": 2, "date": "2026-06-02"},
        {"review": "Smooth performance, clean UI.", "rating": 4, "date": "2026-06-03"},
        {"review": "Overpriced for what it offers.", "rating": 2, "date": "2026-06-04"},
        {"review": "Best phone I've ever owned.", "rating": 5, "date": "2026-06-05"},
        {"review": "Heating issue while charging.", "rating": 2, "date": "2026-06-06"}
    ],
    "laptop": [
        {"review": "Super fast SSD. Boot time is 5 seconds!", "rating": 5, "date": "2026-06-01"},
        {"review": "Keyboard is not backlit. Disappointing.", "rating": 3, "date": "2026-06-02"},
        {"review": "Perfect for coding and college work.", "rating": 4, "date": "2026-06-03"}
    ]
}

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Product Sentiment Analyzer</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: Arial; max-width: 1000px; margin: 0 auto; padding: 20px; background: #f5f5f5; }
     .card { background: white; padding: 20px; border-radius: 8px; margin: 15px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #333; text-align: center; }
        input, button { padding: 12px; font-size: 16px; margin: 5px; }
        input[type="text"] { width: 300px; border: 1px solid #ddd; border-radius: 4px; }
        input[type="file"] { border: 1px solid #ddd; border-radius: 4px; }
        button { background: #4CAF50; color: white; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background: #45a049; }
     .upload-btn { background: #2196F3; }
     .upload-btn:hover { background: #0b7dda; }
     .positive { color: #4CAF50; font-weight: bold; }
     .negative { color: #f44336; font-weight: bold; }
     .neutral { color: #ff9800; font-weight: bold; }
     .review { border-left: 4px solid #ddd; padding: 10px; margin: 10px 0; }
     .stats { display: flex; justify-content: space-around; text-align: center; flex-wrap: wrap; }
     .stat-box { padding: 15px; }
     .stat-number { font-size: 32px; font-weight: bold; }
     .divider { text-align: center; margin: 20px 0; color: #666; }
    </style>
</head>
<body>
    <h1>📊 Product Review Sentiment Analyzer</h1>
    
    <div class="card">
        <h3>Option 1: Analyze Mock Data</h3>
        <input type="text" id="product" placeholder="wireless headphones, smartphone, laptop" value="wireless headphones">
        <button onclick="analyzeMock()">Analyze Reviews</button>
    </div>

    <div class="divider">--- OR ---</div>

    <div class="card">
        <h3>Option 2: Upload Your CSV File</h3>
        <p>CSV la <b>review</b> and <b>rating</b> column irukanum. Date optional.</p>
        <input type="file" id="csvFile" accept=".csv">
        <button class="upload-btn" onclick="analyzeCSV()">Upload & Analyze CSV</button>
    </div>

    <div id="results"></div>

    <script>
        function renderResults(data, source) {
            if(data.error) {
                document.getElementById('results').innerHTML = `<div class="card"><h3>Error: ${data.error}</h3></div>`;
                return;
            }
            
            let pos = data.data.filter(r => r.sentiment === 'Positive').length;
            let neg = data.data.filter(r => r.sentiment === 'Negative').length;
            let neu = data.data.filter(r => r.sentiment === 'Neutral').length;
            let avgRating = (data.data.reduce((sum, r) => sum + r.rating, 0) / data.data.length).toFixed(1);
            
            let html = `
                <div class="card">
                    <h2>Results for: ${data.product} <small>(${source})</small></h2>
                    <div class="stats">
                        <div class="stat-box"><div class="stat-number">${data.total_reviews}</div><div>Total Reviews</div></div>
                        <div class="stat-box"><div class="stat-number">${avgRating}/5</div><div>Avg Rating</div></div>
                        <div class="stat-box"><div class="stat-number positive">${pos}</div><div>Positive</div></div>
                        <div class="stat-box"><div class="stat-number negative">${neg}</div><div>Negative</div></div>
                        <div class="stat-box"><div class="stat-number neutral">${neu}</div><div>Neutral</div></div>
                    </div>
                </div>
                
                <div class="card">
                    <h3>Sentiment Distribution</h3>
                    <canvas id="sentimentChart"></canvas>
                </div>
                
                <div class="card">
                    <h3>All Reviews</h3>
                    ${data.data.map(r => `
                        <div class="review">
                            <span class="${r.sentiment.toLowerCase()}">${r.sentiment}</span> | 
                            Rating: ${r.rating}/5 | 
                            Polarity: ${r.polarity} |
                            Date: ${r.date}
                            <p>${r.review}</p>
                        </div>
                    `).join('')}
                </div>
            `;
            
            document.getElementById('results').innerHTML = html;
            
            new Chart(document.getElementById('sentimentChart'), {
                type: 'doughnut',
                data: {
                    labels: ['Positive', 'Negative', 'Neutral'],
                    datasets: [{ data: [pos, neg, neu], backgroundColor: ['#4CAF50', '#f44336', '#ff9800'] }]
                }
            });
        }

        function analyzeMock() {
            const product = document.getElementById('product').value;
            fetch(`/api/analyze?product=${product}`)
             .then(res => res.json())
             .then(data => renderResults(data, 'Mock Data'));
        }
        
        function analyzeCSV() {
            const fileInput = document.getElementById('csvFile');
            const file = fileInput.files[0];
            if (!file) {
                alert('Please select a CSV file first!');
                return;
            }
            
            const formData = new FormData();
            formData.append('file', file);
            
            fetch('/api/upload_csv', { method: 'POST', body: formData })
             .then(res => res.json())
             .then(data => renderResults(data, 'Uploaded CSV'));
        }
        
        analyzeMock();
    </script>
</body>
</html>
'''

def analyze_reviews(reviews_list):
    results = []
    for item in reviews_list:
        blob = TextBlob(str(item['review']))
        polarity = blob.sentiment.polarity
        if polarity > 0.1:
            sentiment = "Positive"
        elif polarity < -0.1:
            sentiment = "Negative"
        else:
            sentiment = "Neutral"
        results.append({
            "review": item['review'],
            "rating": float(item['rating']),
            "date": item.get('date', 'N/A'),
            "sentiment": sentiment,
            "polarity": round(polarity, 2)
        })
    return results

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/analyze')
def api_analyze():
    product = request.args.get('product', '').lower().strip()
    if not product:
        return jsonify({"error": "Product name required"}), 400
    reviews = MOCK_DATA.get(product, [])
    if not reviews:
        return jsonify({"error": f"No data found for '{product}'. Try: wireless headphones, smartphone, laptop"}), 404
    results = analyze_reviews(reviews)
    return jsonify({"product": product.title(), "total_reviews": len(results), "data": results})

@app.route('/api/upload_csv', methods=['POST'])
def upload_csv():
    if 'file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    
    try:
        df = pd.read_csv(io.StringIO(file.stream.read().decode("UTF8")))
        
        if 'review' not in df.columns or 'rating' not in df.columns:
            return jsonify({"error": "CSV must have 'review' and 'rating' columns"}), 400
        
        reviews_list = df.to_dict('records')
        results = analyze_reviews(reviews_list)
        
        return jsonify({
            "product": file.filename,
            "total_reviews": len(results),
            "data": results
        })
    except Exception as e:
        return jsonify({"error": f"Failed to process CSV: {str(e)}"}), 500

if __name__ == '__main__':
    print("Server starting... Open http://127.0.0.1:5000")
    app.run(debug=True)