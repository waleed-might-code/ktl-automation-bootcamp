import os
import base64
import io
from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv
from PIL import Image

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def resize_image(image_file):
    """Resize image to max 1024px while maintaining aspect ratio"""
    img = Image.open(image_file)
    
    # Convert RGBA to RGB if necessary
    if img.mode == 'RGBA':
        img = img.convert('RGB')
    
    # Resize if larger than 1024px
    max_size = 1024
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = tuple(int(dim * ratio) for dim in img.size)
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    
    # Convert to base64
    buffered = io.BytesIO()
    img.save(buffered, format="JPEG", quality=85)
    img_str = base64.b64encode(buffered.getvalue()).decode()
    
    return img_str

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'No image uploaded'}), 400
        
        image_file = request.files['image']
        caption = request.form.get('caption', '').strip()
        
        if image_file.filename == '':
            return jsonify({'error': 'No image selected'}), 400
        
        # Resize and encode image
        img_base64 = resize_image(image_file)
        
        # Build prompt
        prompt = f"""Analyze this social media post image{"with caption: '" + caption + "'" if caption else ""}.

Provide a brutally honest analysis with these exact fields:

1. VERDICT: Choose ONE: "Post It", "Fix It", or "Delete It"
2. VIRAL_SCORE: Rate 0-100 for viral potential
3. WHAT_WORKS: What's good about this post (be specific)
4. WHAT_FEELS_OFF: What's cringe, try-hard, or off (be blunt)
5. BETTER_CAPTION: Suggest a better caption (even if original is good)
6. FINAL_VERDICT: One sentence blunt truth

Be savage but helpful. No sugarcoating."""

        # Call Groq vision API
        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{img_base64}"
                        }
                    }
                ]
            }],
            temperature=0.8,
            max_tokens=1000
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        result = {
            'verdict': '',
            'viral_score': '',
            'what_works': '',
            'what_feels_off': '',
            'better_caption': '',
            'final_verdict': ''
        }
        
        current_field = None
        for line in lines:
            line = line.strip()
            if 'VERDICT:' in line.upper():
                result['verdict'] = line.split(':', 1)[1].strip()
                current_field = 'verdict'
            elif 'VIRAL_SCORE:' in line.upper() or 'VIRAL SCORE:' in line.upper():
                result['viral_score'] = line.split(':', 1)[1].strip()
                current_field = 'viral_score'
            elif 'WHAT_WORKS:' in line.upper() or 'WHAT WORKS:' in line.upper():
                result['what_works'] = line.split(':', 1)[1].strip()
                current_field = 'what_works'
            elif 'WHAT_FEELS_OFF:' in line.upper() or 'WHAT FEELS OFF:' in line.upper():
                result['what_feels_off'] = line.split(':', 1)[1].strip()
                current_field = 'what_feels_off'
            elif 'BETTER_CAPTION:' in line.upper() or 'BETTER CAPTION:' in line.upper():
                result['better_caption'] = line.split(':', 1)[1].strip()
                current_field = 'better_caption'
            elif 'FINAL_VERDICT:' in line.upper() or 'FINAL VERDICT:' in line.upper():
                result['final_verdict'] = line.split(':', 1)[1].strip()
                current_field = 'final_verdict'
            elif current_field and line:
                result[current_field] += ' ' + line
        
        # Clean up results
        for key in result:
            result[key] = result[key].strip()
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5007, debug=False)
