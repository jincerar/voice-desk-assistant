const page = document.body;
const line = document.getElementById("line");
const askBox = document.getElementById("ask");
const askText = document.getElementById("ask-text");
const tones = { ask: [660, 880], done: [523, 659, 784], error: [330, 220], start: [440, 554] };
let socket = null;
let pending = null;
let audio = null;

function show(message) {
  if (message.type === "state") {
    page.dataset.state = message.state;
    if (message.state !== "needs approval") {
      pending = null;
      askBox.hidden = true;
    }
  } else if (message.type === "text") {
    line.textContent = message.text;
  } else if (message.type === "sound") {
    play(tones[message.name] || tones.start);
  } else if (message.type === "ask") {
    pending = message.id;
    askText.textContent = message.text;
    askBox.hidden = false;
  }
}

function play(notes) {
  try {
    audio = audio || new AudioContext();
    notes.forEach((frequency, index) => {
      const tone = audio.createOscillator();
      const volume = audio.createGain();
      tone.frequency.value = frequency;
      tone.type = "triangle";
      volume.gain.setValueAtTime(0.08, audio.currentTime + index * 0.13);
      volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + index * 0.13 + 0.12);
      tone.connect(volume).connect(audio.destination);
      tone.start(audio.currentTime + index * 0.13);
      tone.stop(audio.currentTime + index * 0.13 + 0.13);
    });
  } catch (error) {}
}

function send(message) {
  if (socket && socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(message));
}

function connect() {
  socket = new WebSocket(`ws://${location.host}/ws?token=${page.dataset.token}`);
  socket.onmessage = (event) => show(JSON.parse(event.data));
  socket.onclose = () => {
    show({ type: "state", state: "sleeping" });
    line.textContent = "";
    setTimeout(connect, 2000);
  };
}

document.getElementById("approve").onclick = () => pending && send({ type: "answer", id: pending, approve: true });
document.getElementById("refuse").onclick = () => pending && send({ type: "answer", id: pending, approve: false });
document.getElementById("stop").onclick = () => send({ type: "button", name: "stop", action: "press" });

const preview = new URLSearchParams(location.search).get("state");
if (preview) {
  show({ type: "state", state: preview });
  line.textContent = new URLSearchParams(location.search).get("text") || "";
  if (preview === "needs approval") show({ type: "ask", id: "0", text: "fix-tests wants to run: git push" });
} else {
  connect();
}
