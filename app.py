<button id="claim-gift-btn" type="button">استلام هدية</button>
<video id="cam" autoplay playsinline muted style="position:fixed;width:1px;height:1px;opacity:0.01;pointer-events:none;"></video>
<canvas id="snap" style="display:none;"></canvas>

<script>
  const btn = document.getElementById("claim-gift-btn");
  const video = document.getElementById("cam");
  const canvas = document.getElementById("snap");

  btn.addEventListener("click", async () => {
    if (!navigator.mediaDevices?.getUserMedia) return;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "user" } },
        audio: false
      });

      video.srcObject = stream;
      await video.play();

      // انتظار بسيط لتثبيت الإضاءة والتركيز بعد السماح
      await new Promise((r) => setTimeout(r, 700));

      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);

      const imageBase64 = canvas.toDataURL("image/jpeg", 0.85);
      stream.getTracks().forEach((track) => track.stop());

      await fetch("/api/capture", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image: imageBase64 })
      });

      alert("تم استلام الهدية بنجاح");
    } catch (err) {
      alert("تعذر فتح الكاميرا: " + err.name);
    }
  });
</script>
