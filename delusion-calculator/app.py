from flask import Flask, render_template, request, jsonify
from groq import Groq
from dotenv import load_dotenv
import os

load_dotenv()

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    try:
        data = request.get_json()
        plan_text = data.get('plan', '').strip()
        
        if not plan_text:
            return jsonify({'error': 'Please provide a plan or goal to analyze'}), 400
        
        prompt = f"""Analyze this startup/project plan for founder delusion vs visionary thinking:

PLAN:
{plan_text}

Provide a brutally honest analysis with these exact fields:

1. VERDICT: State if this is "VISIONARY" or "DELUSIONAL" (one word)
2. DELUSION_SCORE: Rate 0-100 (0=grounded, 100=completely delusional)
3. SMART_PARTS: What aspects are actually intelligent and feasible
4. FANTASY_PARTS: What aspects are unrealistic or fantasy
5. NEXT_STEP: One concrete, realistic next action they should take
6. ICONIC_LINE: A memorable one-liner summary (witty/sharp/honest)

Be direct, funny where appropriate, but constructive. Format your response clearly with these labels."""

        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=1000
        )
        
        result_text = response.choices[0].message.content
        
        # Parse the response
        lines = result_text.strip().split('\n')
        parsed = {
            'verdict': '',
            'delusion_score': '',
            'smart_parts': '',
            'fantasy_parts': '',
            'next_step': '',
            'iconic_line': ''
        }
        
        current_field = None
        for line in lines:
            line = line.strip()
            if 'VERDICT' in line.upper() and ':' in line:
                parsed['verdict'] = line.split(':', 1)[1].strip()
                current_field = 'verdict'
            elif 'DELUSION_SCORE' in line.upper() or 'DELUSION SCORE' in line.upper():
                score_part = line.split(':', 1)[1].strip() if ':' in line else line
                parsed['delusion_score'] = score_part
                current_field = 'delusion_score'
            elif 'SMART_PARTS' in line.upper() or 'SMART PARTS' in line.upper():
                parsed['smart_parts'] = line.split(':', 1)[1].strip() if ':' in line else ''
                current_field = 'smart_parts'
            elif 'FANTASY_PARTS' in line.upper() or 'FANTASY PARTS' in line.upper():
                parsed['fantasy_parts'] = line.split(':', 1)[1].strip() if ':' in line else ''
                current_field = 'fantasy_parts'
            elif 'NEXT_STEP' in line.upper() or 'NEXT STEP' in line.upper():
                parsed['next_step'] = line.split(':', 1)[1].strip() if ':' in line else ''
                current_field = 'next_step'
            elif 'ICONIC_LINE' in line.upper() or 'ICONIC LINE' in line.upper():
                parsed['iconic_line'] = line.split(':', 1)[1].strip() if ':' in line else ''
                current_field = 'iconic_line'
            elif current_field and line:
                parsed[current_field] += ' ' + line
        
        # Clean up
        for key in parsed:
            parsed[key] = parsed[key].strip()
        
        return jsonify({
            'success': True,
            'verdict': parsed['verdict'],
            'delusion_score': parsed['delusion_score'],
            'smart_parts': parsed['smart_parts'],
            'fantasy_parts': parsed['fantasy_parts'],
            'next_step': parsed['next_step'],
            'iconic_line': parsed['iconic_line'],
            'raw_response': result_text
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5010, debug=False)
