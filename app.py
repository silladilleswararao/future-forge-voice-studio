import os
import re
import uuid
import asyncio
import edge_tts
from flask import Flask, render_template_string, request, send_file, jsonify

app = Flask(__name__)
OUTPUT_DIR = "generated_audio"
os.makedirs(OUTPUT_DIR, exist_ok=True)

VOICES = [
    {"id": "en-US-ChristopherNeural", "name": "Christopher — Deep Storyteller & Suspense Narrator (US Male)"},
    {"id": "en-US-AndrewMultilingualNeural", "name": "Andrew — Warm, Natural YouTube Explainer (US Male)"},
    {"id": "en-US-BrianMultilingualNeural", "name": "Brian — Clear Tech & Documentary Narrator (US Male)"},
    {"id": "en-US-AvaMultilingualNeural", "name": "Ava — Expressive Story & Explainer Voice (US Female)"},
    {"id": "en-US-AriaNeural", "name": "Aria — Emotional & Dramatic Storyteller (US Female)"},
    {"id": "en-GB-RyanNeural", "name": "Ryan — Cinematic Story & History Narrator (UK Male)"},
    {"id": "en-GB-SoniaNeural", "name": "Sonia — Dramatic Fiction & Mystery Voice (UK Female)"},
    {"id": "en-IN-PrabhatNeural", "name": "Prabhat — Indian Explainer & Story Narrator (Male)"},
    {"id": "en-IN-NeerjaNeural", "name": "Neerja — Natural Indian Explainer & Storyteller (Female)"},
    {"id": "te-IN-MohanNeural", "name": "Mohan — Telugu Storyteller & Explainer (Male)"},
    {"id": "te-IN-ShrutiNeural", "name": "Shruti — Telugu Storyteller & Explainer (Female)"},
]

EXPRESSIONS = {
    "explainer": {
        "label": "YouTube Explainer (Clear, Engaging & Natural)",
        "rate": "+2%",
        "pitch": "+1Hz",
        "pause_ms": 350,
        "preview": "Hey there! Today we are breaking down how this works in simple steps."
    },
    "storyteller": {
        "label": "Dramatic Storyteller (Expressive & Immersive)",
        "rate": "-6%",
        "pitch": "-2Hz",
        "pause_ms": 550,
        "preview": "Behind the heavy iron door... a quiet secret was waiting to be told."
    },
    "horror": {
        "label": "Horror & Dark Suspense (Slow, Deep & Tense)",
        "rate": "-15%",
        "pitch": "-8Hz",
        "pause_ms": 750,
        "preview": "Do not look behind you... the footsteps just stopped right outside."
    },
    "emotional": {
        "label": "Emotional & Heartfelt (Soft, Warm & Feeling)",
        "rate": "-10%",
        "pitch": "-1Hz",
        "pause_ms": 600,
        "preview": "Sometimes the smallest moments stay with us longer than we ever expect."
    },
    "energetic": {
        "label": "High-Energy Hook / Action (Fast & Punchy)",
        "rate": "+10%",
        "pitch": "+3Hz",
        "pause_ms": 250,
        "preview": "Wait until you see what happens next—you will not believe this!"
    }
}

def format_expressive_text(raw_text, pause_ms):
    text = raw_text.strip()
    text = re.sub(r'\.\.\.+', ', ', text)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n\n".join(lines)

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Future Forge Voice Studio — Expressive AI Voices</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; background: #090d16; color: #f1f5f9; max-width: 760px; margin: 28px auto; padding: 0 16px; }
    .card { background: #111827; border: 1px solid #1f2937; border-radius: 14px; padding: 22px; box-shadow: 0 10px 25px rgba(0,0,0,0.4); }
    h1 { color: #38bdf8; margin: 0 0 6px; font-size: 24px; }
    p.sub { color: #94a3b8; margin: 0 0 18px; font-size: 14px; }
    label { display: block; margin: 15px 0 6px; font-weight: 600; color: #e2e8f0; font-size: 14px; }
    textarea, select { width: 100%; padding: 12px; border-radius: 8px; border: 1px solid #334155; background: #1e293b; color: #f8fafc; font-size: 15px; box-sizing: border-box; }
    textarea { min-height: 175px; resize: vertical; line-height: 1.55; }
    .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
    @media (max-width: 600px) { .grid { grid-template-columns: 1fr; } }
    .tip { font-size: 12.5px; color: #94a3b8; margin-top: 6px; }
    .btn-preview { margin-top: 10px; padding: 9px 14px; border: 1px solid #38bdf8; border-radius: 8px; background: #0f172a; color: #38bdf8; font-size: 13.5px; font-weight: 600; cursor: pointer; width: 100%; }
    .btn-preview:hover { background: #1e293b; }
    .btn-main { margin-top: 20px; padding: 14px 22px; border: none; border-radius: 8px; background: linear-gradient(90deg, #0284c7, #2563eb); color: white; font-size: 16px; font-weight: 600; cursor: pointer; width: 100%; }
    .btn-main:hover { opacity: 0.92; }
    #status { margin-top: 12px; color: #fbbf24; font-size: 14px; min-height: 20px; }
    audio { width: 100%; margin-top: 14px; }
    a.dl { display: inline-block; margin-top: 10px; padding: 10px 16px; background: #1e293b; border: 1px solid #38bdf8; border-radius: 8px; color: #38bdf8; font-weight: 600; text-decoration: none; font-size: 14px; }
  </style>
</head>
<body>
  <div class="card">
    <h1>Future Forge — Expressive Voice Studio</h1>
    <p class="sub">Preview any voice and mood first, then generate your full voiceover MP3.</p>

    <label for="script">1. Paste Your Script</label>
    <textarea id="script" placeholder="Write your story or explainer script here...&#10;&#10;Use separate lines or '...' where you want natural breathing pauses!"></textarea>
    <div class="tip">Pro tip: Put each dramatic sentence on a new line and use '!' or '?' so the AI adds real vocal emotion and pauses.</div>

    <div class="grid">
      <div>
        <label for="voice">2. Choose Voice</label>
        <select id="voice">
          {% for v in voices %}
            <option value="{{ v.id }}">{{ v.name }}</option>
          {% endfor %}
        </select>
        <button type="button" class="btn-preview" onclick="previewVoice()">Preview Selected Voice</button>
      </div>

      <div>
        <label for="style">3. Feeling & Delivery Style</label>
        <select id="style">
          {% for key, s in styles.items() %}
            <option value="{{ key }}">{{ s.label }}</option>
          {% endfor %}
        </select>
      </div>
    </div>

    <button type="button" class="btn-main" onclick="generateVoice()">Generate Full Voiceover (MP3)</button>
    <div id="status"></div>
    <audio id="player" controls style="display:none;"></audio>
    <a id="downloadLink" class="dl" style="display:none;">Download Voiceover MP3</a>
  </div>

  <script>
    async function previewVoice() {
      const voice = document.getElementById("voice").value;
      const style = document.getElementById("style").value;
      const status = document.getElementById("status");
      status.textContent = "Loading quick voice preview...";
      try {
        const res = await fetch("/preview", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ voice, style })
        });
        const data = await res.json();
        if (data.error) { status.textContent = data.error; return; }
        status.textContent = "Playing preview. Click 'Generate Full Voiceover' when ready.";
        const player = document.getElementById("player");
        player.src = data.url;
        player.style.display = "block";
        player.play();
      } catch (e) {
        status.textContent = "Could not load preview. Please try again.";
      }
    }

    async function generateVoice() {
      const text = document.getElementById("script").value.trim();
      const voice = document.getElementById("voice").value;
      const style = document.getElementById("style").value;
      const status = document.getElementById("status");
      if (!text) { status.textContent = "Please paste your script first."; return; }
      status.textContent = "Generating full expressive voiceover...";
      try {
        const res = await fetch("/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, voice, style })
        });
        const data = await res.json();
        if (data.error) { status.textContent = data.error; return; }
        status.textContent = "Done! Listen below or download your MP3.";
        const player = document.getElementById("player");
        player.src = data.url;
        player.style.display = "block";
        player.play();
        const dl = document.getElementById("downloadLink");
        dl.href = data.url;
        dl.download = "future_forge_voiceover.mp3";
        dl.style.display = "inline-block";
      } catch (e) {
        status.textContent = "Something went wrong. Please try again.";
      }
    }
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE, voices=VOICES, styles=EXPRESSIONS)

@app.route("/preview", methods=["POST"])
def preview():
    data = request.get_json() or {}
    voice = data.get("voice", "en-US-AndrewMultilingualNeural")
    style_key = data.get("style", "explainer")
    style = EXPRESSIONS.get(style_key, EXPRESSIONS["explainer"])
    sample_text = style["preview"]

    filename = f"preview_{uuid.uuid4().hex}.mp3"
    filepath = os.path.join(OUTPUT_DIR, filename)

    async def _tts():
        communicate = edge_tts.Communicate(
            sample_text,
            voice,
            rate=style["rate"],
            pitch=style["pitch"]
        )
        await communicate.save(filepath)

    asyncio.run(_tts())
    return jsonify({"url": f"/audio/{filename}"})

@app.route("/generate", methods=["POST"])
def generate():
    data = request.get_json() or {}
    raw_text = (data.get("text") or "").strip()
    voice = data.get("voice", "en-US-AndrewMultilingualNeural")
    style_key = data.get("style", "explainer")
    style = EXPRESSIONS.get(style_key, EXPRESSIONS["explainer"])

    if not raw_text:
        return jsonify({"error": "Please enter some text."}), 400

    clean_text = format_expressive_text(raw_text, style["pause_ms"])
    filename = f"{uuid.uuid4().hex}.mp3"
    filepath = os.path.join(OUTPUT_DIR, filename)

    async def _tts():
        communicate = edge_tts.Communicate(
            clean_text,
            voice,
            rate=style["rate"],
            pitch=style["pitch"]
        )
        await communicate.save(filepath)

    asyncio.run(_tts())
    return jsonify({"url": f"/audio/{filename}"})

@app.route("/audio/<filename>")
def serve_audio(filename):
    return send_file(os.path.join(OUTPUT_DIR, filename), mimetype="audio/mpeg")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))