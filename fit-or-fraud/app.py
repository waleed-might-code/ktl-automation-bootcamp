from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv
from PIL import Image
import os
import io
import base64

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max upload

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
        
        file = request.files['image']
        if file.filename == '':
            return jsonify({'error': 'No image selected'}), 400
        
        # Read and resize image
        img = Image.open(file.stream)
        
        # Convert to RGB if needed
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Resize to max 1024px
        max_size = 1024
        if img.width > max_size or img.height > max_size:
            ratio = min(max_size / img.width, max_size / img.height)
            new_size = (int(img.width * ratio), int(img.height * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
        
        # Convert to base64
        buffered = io.BytesIO()
        img.save(buffered, format="JPEG", quality=85)
        img_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
        
        # Call Groq vision API
        prompt = """Analyze this outfit photo and provide a brutally honest fashion critique. Return your analysis in this EXACT format:

VERDICT: [Either "FIT" or "FRAUD" - one word only]
DRIP_SCORE: [0-100 number only]
CONFIDENCE_SCORE: [0-100 number only]
WHAT_WORKS: [2-3 sentences about what's good]
WHAT_RUINS_IT: [2-3 sentences about what's bad or off]
CLOSING_LINE: [One dramatic, memorable closing statement]

Be honest, witty, and specific. Focus on style cohesion, confidence in the look, color coordination, fit, and whether it feels authentic or try-hard."""

        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}}
                ]
            }],
            temperature=0.8,
            max_tokens=500
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        result = {}
        
        for line in lines:
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower().replace('_', '')
                value = value.strip()
                
                if 'verdict' in key:
                    result['verdict'] = value
                elif 'drip' in key or 'dripscore' in key:
                    result['drip_score'] = value
                elif 'confidence' in key or 'confidencescore' in key:
                    result['confidence_score'] = value
                elif 'works' in key or 'whatworks' in key:
                    result['what_works'] = value
                elif 'ruins' in key or 'whatruinsit' in key:
                    result['what_ruins_it'] = value
                elif 'closing' in key or 'closingline' in key:
                    result['closing_line'] = value
        
        # Fallback if parsing fails
        if not result:
            result = {
                'verdict': 'FIT' if 'fit' in result_text.lower() else 'FRAUD',
                'drip_score': '75',
                'confidence_score': '70',
                'what_works': 'Style analysis completed.',
                'what_ruins_it': 'See full analysis.',
                'closing_line': result_text[:200]
            }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5108, debug=False)
