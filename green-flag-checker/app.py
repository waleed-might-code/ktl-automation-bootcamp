import os
import re
import zipfile
from io import BytesIO
from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def parse_whatsapp_chat(text):
    """Parse WhatsApp chat export and extract messages"""
    lines = text.split('\n')
    messages = []
    
    # WhatsApp format: [date, time] Name: Message
    pattern = r'\[?(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AP]M)?)\]?\s*-?\s*([^:]+):\s*(.+)'
    
    for line in lines:
        match = re.match(pattern, line)
        if match:
            date, time, name, message = match.groups()
            messages.append({
                'date': date,
                'time': time,
                'name': name.strip(),
                'message': message.strip()
            })
    
    return messages

def analyze_chat(messages):
    """Analyze chat for green/red flags"""
    if not messages:
        return None
    
    # Create summary
    total = len(messages)
    names = list(set([m['name'] for m in messages]))
    
    summary = f"Chat analysis: {total} messages between {', '.join(names[:3])}\n\n"
    summary += "Sample messages:\n"
    for msg in messages[:20]:
        summary += f"{msg['name']}: {msg['message']}\n"
    
    if len(messages) > 20:
        summary += f"\n... and {len(messages) - 20} more messages"
    
    prompt = f"""Analyze this WhatsApp chat for relationship green flags and red flags.

{summary}

Provide your analysis in this EXACT format:

VERDICT: [Green Flag or Red Flag]
SCORE: [number out of 100]
REASONS:
1. [First reason with specific evidence from messages]
2. [Second reason with specific evidence]
3. [Third reason with specific evidence]
VIBE: [Short 1-2 sentence vibe summary]
CLOSING: [Funny one-liner about the relationship]

Focus on: tone, reciprocity, care, effort, communication patterns, respect, and emotional availability."""

    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.8,
        max_tokens=1000
    )
    
    return response.choices[0].message.content

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Handle zip files
        if file.filename.endswith('.zip'):
            with zipfile.ZipFile(BytesIO(file.read())) as z:
                txt_files = [f for f in z.namelist() if f.endswith('.txt')]
                if not txt_files:
                    return jsonify({'error': 'No .txt file found in zip'}), 400
                
                with z.open(txt_files[0]) as f:
                    content = f.read().decode('utf-8', errors='ignore')
        else:
            content = file.read().decode('utf-8', errors='ignore')
        
        messages = parse_whatsapp_chat(content)
        
        if not messages:
            return jsonify({'error': 'Could not parse chat format'}), 400
        
        analysis = analyze_chat(messages)
        
        # Parse the response
        result = {
            'verdict': '',
            'score': 0,
            'reasons': [],
            'vibe': '',
            'closing': ''
        }
        
        lines = analysis.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if line.startswith('VERDICT:'):
                result['verdict'] = line.replace('VERDICT:', '').strip()
            elif line.startswith('SCORE:'):
                score_text = line.replace('SCORE:', '').strip()
                result['score'] = int(re.search(r'\d+', score_text).group())
            elif line.startswith('REASONS:'):
                current_section = 'reasons'
            elif line.startswith('VIBE:'):
                result['vibe'] = line.replace('VIBE:', '').strip()
                current_section = None
            elif line.startswith('CLOSING:'):
                result['closing'] = line.replace('CLOSING:', '').strip()
                current_section = None
            elif current_section == 'reasons' and line and line[0].isdigit():
                result['reasons'].append(line)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5100, debug=True)
