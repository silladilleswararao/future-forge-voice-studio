import os
import tempfile
import asyncio
import edge_tts
from flask import Flask, request, send_file, render_template_string

app = Flask(__name__)

VOICES = [
    ("en-US-ChristopherNeural", "Christopher (US Male - Dramatic & Deep)"),
    ("en-US-GuyNeural", "Guy (US Male - Crisp & Clear)"),
    ("en-US-JennyNeural", "Jenny (US Female - Smooth & Energetic)"),
    ("en-IN-PrabhatNeural", "Prabhat (Indian Male - Clear)"),
    ("en-IN-NeerjaNeural", "Neerja (Indian Female - Natural)"),
]

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Future Forge Voice Studio</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      background: #0f172a;
      color: #f8fafc;
      margin: 0;
      padding: 20px;
    }
    .container {
      max-width: 720px;
      margin: 0 auto;
      background: #1e293b;
      padding: 24px;
      border-radius: 14px;
      box-shadow: 0 10px 25px rgba(0,0,0,0.35);
    }
    h1 { margin-top: 0; color: #38bdf8; }
    p.sub { color: #94a3b8; margin-bottom: 20px; }
    label { display: block; margin: 14px 0 6px; font-weight: bold; }
    textarea, select, input[type="range"] {
      width: 100%;
      box-sizing: border-box;
      border-radius: 8px;
      border: 1px solid #334155;
      background: #0f172a;
      color: #f8fafc;
      padding: 10px;
      font-size: 15px;
    }
    button {
      margin-top: 16px;
      padding: 12px 18px;
      font-size: 15px;
      font-weight: bold;
      border: none;
      border-radius: 8px;
      cursor: pointer;
      background: #2563eb;
      color: white;
    }
    button.record { background: #dc2626; margin-right: 8px; }
    button.stop { background: #475569; }
    .card {
      margin-top: 24px;
      padding-top: 18px;
      border-top: 1px solid #334155;
    }
    audio { width: 100%; margin-top: 14px; }
    a.download-btn {
      display: inline-block;
      margin-top: 10px;
      color: #38bdf8;
      font-weight: bold;
      text-decoration: none;
    }
  </style>
</head>
<body>
  <div class="container">
    <h1>Future Forge with Dille — Voice Studio</h1>
    <p class="sub">Convert any script to speech, choose a voice person, adjust speed, or record your own voice.</p>

    <label for="script">1. Paste Your Script</label>
    <textarea id="script" rows="7" placeholder="Paste your YouTube script here..."></textarea>

    <label for="voice">2. Select Voice Person</label>
    <select id="voice">
      {% for vid, vname in voices %}
      <option value="{{ vid }}">{{ vname }}</option>
      {% endfor %}
    </select>

    <label for="speed">3. Speaking Speed: <span id="speedVal">+10%</span></label>
    <input type="range" id="speed" min="-30" max="40" step="5" value="10"
      oninput="document.getElementById('speedVal').innerText = (this.value >= 0 ? '+' : '') + this.value + '%'" />

    <button id="genBtn" onclick="generateVoice()">Generate Voiceover MP3</button>
    <p id="status" style="color:#fbbf24;"></p>

    <div id="ttsResult" style="display:none;">
      <audio id="ttsAudio" controls></audio>
      <a id="ttsDownload" class="download-btn" download="future_forge_voiceover.mp3">Download MP3</a>
    </div>

    <div class="card">
      <h3>Record Your Own Voice</h3>
      <button class="record" onclick="startRecording()">Record My Voice</button>
      <button class="stop" onclick="stopRecording()">Stop</button>
      <p id="recStatus" style="color:#94a3b8;"></p>
      <div id="recResult" style="display:none;">
        <audio id="recAudio" controls></audio>
        <a id="recDownload" class="download-btn" download="my_recorded_voice.webm">Download My Recording</a>
      </div>
    </div>
  </div>

  <script>
    async function generateVoice() {
      const script = document.getElementById("script").value.trim();
      const voice = document.getElementById("voice").value;
      const speed = parseInt(document.getElementById("speed").value, 10);
      const status = document.getElementById("status");
      if (!script) {
        status.innerText = "Please paste a script first.";
        return;
      }
      status.innerText = "Generating voiceover...";
      const res = await fetch("/synthesize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ script, voice, speed })
      });
      if (!res.ok) {
        status.innerText = "Error generating audio. Try a shorter script.";
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      document.getElementById("ttsAudio").src = url;
      document.getElementById("ttsDownload").href = url;
      document.getElementById("ttsResult").style.display = "block";
      status.innerText = "Ready!";
    }

    let mediaRecorder;
    let chunks = [];

    async function startRecording() {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunks = [];
      mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.ondataavailable = e => chunks.push(e.data);
      mediaRecorder.onstop = () => {
        const blob = new Blob(chunks, { type: "audio/webm" });
        const url = URL.createObjectURL(blob);
        document.getElementById("recAudio").src = url;
        document.getElementById("recDownload").href = url;
        document.getElementById("recResult").style.display = "block";
        document.getElementById("recStatus").innerText = "Recording saved!";
      };
      mediaRecorder.start();
      document.getElementById("recStatus").innerText = "Recording... speak into your mic.";
    }

    function stopRecording() {
      if (mediaRecorder && mediaRecorder.state !== "inactive") {
        mediaRecorder.stop();
      }
    }
  </script>
</body>
</html>
"""


async def create_mp3(text, voice, rate):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    tmp.close()
    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(tmp.name)
    return tmp.name


@app.route("/")
def index():
    return render_template_string(HTML_PAGE, voices=VOICES)


@app.route("/synthesize", methods=["POST"])
def synthesize():
    data = request.get_json(force=True)
    script = (data.get("script") or "").strip()
    voice = data.get("voice") or "en-US-ChristopherNeural"
    speed = int(data.get("speed") or 0)
    if not script:
        return {"error": "Empty script"}, 400
    rate_str = f"{speed:+d}%"
    path = asyncio.run(create_mp3(script, voice, rate_str))
    return send_file(path, mimetype="audio/mpeg", as_attachment=True, download_name="voiceover.mp3")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)