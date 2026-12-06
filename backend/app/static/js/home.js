(() => {
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }

  const farmerSvg = document.getElementById("farmer-svg");
  const farmerHead = document.getElementById("farmer-head");
  const phoneArm = document.getElementById("farmer-phone-arm");
  const eyeL = document.getElementById("eye-l");
  const eyeR = document.getElementById("eye-r");
  const badges = Array.from(document.querySelectorAll("#farmer-stage .badge-i"));

  if (!farmerSvg) return;

  let targetX = 0;
  let targetY = 0;
  let currentX = 0;
  let currentY = 0;
  let rafId = null;

  function animate() {
    currentX += (targetX - currentX) * 0.14;
    currentY += (targetY - currentY) * 0.14;

    const tiltDeg = currentX * 2.2;
    farmerSvg.style.transform = `translate3d(${(currentX * 14).toFixed(2)}px, ${(currentY * 8).toFixed(2)}px, 0) rotate(${tiltDeg.toFixed(2)}deg)`;

    if (farmerHead) {
      farmerHead.setAttribute(
        "transform",
        `translate(${(currentX * 3.5).toFixed(2)} ${(currentY * 2.5).toFixed(2)})`
      );
    }
    if (phoneArm) {
      phoneArm.setAttribute(
        "transform",
        `translate(${(currentX * 2.5).toFixed(2)} ${(currentY * -2.0).toFixed(2)})`
      );
    }
    if (eyeL && eyeR) {
      const ex = (currentX * 2.4).toFixed(2);
      const ey = (currentY * 1.8).toFixed(2);
      eyeL.setAttribute("cx", String(95 + parseFloat(ex)));
      eyeL.setAttribute("cy", String(92 + parseFloat(ey)));
      eyeR.setAttribute("cx", String(116 + parseFloat(ex)));
      eyeR.setAttribute("cy", String(92 + parseFloat(ey)));
    }

    badges.forEach((badge) => {
      const depth = parseFloat(badge.dataset.depth || "1.2");
      badge.style.transform = `translate3d(${(-currentX * 10 * depth).toFixed(2)}px, ${(-currentY * 8 * depth).toFixed(2)}px, 0)`;
    });

    if (Math.abs(targetX - currentX) > 0.002 || Math.abs(targetY - currentY) > 0.002) {
      rafId = requestAnimationFrame(animate);
    } else {
      rafId = null;
    }
  }

  window.addEventListener("pointermove", (ev) => {
    const nx = (ev.clientX / Math.max(window.innerWidth, 1)) * 2 - 1;
    const ny = (ev.clientY / Math.max(window.innerHeight, 1)) * 2 - 1;
    targetX = Math.max(-1, Math.min(1, nx));
    targetY = Math.max(-1, Math.min(1, ny));
    if (!rafId) {
      rafId = requestAnimationFrame(animate);
    }
  });

  window.addEventListener("pointerleave", () => {
    targetX = 0;
    targetY = 0;
    if (!rafId) {
      rafId = requestAnimationFrame(animate);
    }
  });
})();
