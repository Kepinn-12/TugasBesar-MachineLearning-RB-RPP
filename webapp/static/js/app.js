(() => {
  const modal = document.getElementById('welcome-modal');
  const form = document.getElementById('prediction-form');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  if (modal) {
    const closeButton = modal.querySelector('[data-dismiss-welcome]');
    const wasWelcomed = sessionStorage.getItem('ram-price-welcomed') === 'yes';
    const dismissModal = () => {
      modal.hidden = true;
      document.body.classList.remove('modal-open');
      sessionStorage.setItem('ram-price-welcomed', 'yes');
    };

    if (!wasWelcomed) {
      modal.hidden = false;
      document.body.classList.add('modal-open');
      closeButton?.focus();
    }

    modal.querySelectorAll('[data-dismiss-welcome]').forEach((button) => {
      button.addEventListener('click', () => {
        dismissModal();
        if (button.classList.contains('welcome-cta')) {
          form?.querySelector('input, select')?.focus();
        }
      });
    });

    modal.addEventListener('click', (event) => {
      if (event.target === modal) dismissModal();
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && !modal.hidden) dismissModal();
    });
  }

  const readValue = (name) => {
    const selected = form?.querySelector(`[name="${name}"]:checked`);
    const field = selected || form?.elements.namedItem(name);
    return field?.value?.trim() || '';
  };

  const visual = {
    generation: readValue('ram_generation') || 'DDR4',
    capacity: Number(readValue('capacity_gb')) || 16,
    capacityTarget: Number(readValue('capacity_gb')) || 16,
    speed: Number(readValue('bus_speed_mhz')) || 3200,
    speedTarget: Number(readValue('bus_speed_mhz')) || 3200,
    unit: readValue('unit_type') || 'Single',
    pointer: null,
    ripples: [],
    lastFrame: 0,
  };

  const generationPreview = document.querySelector('[data-hero-generation]');
  const capacityPreview = document.querySelector('[data-hero-capacity]');
  const speedPreview = document.querySelector('[data-hero-speed]');
  const previewNodes = {
    generation: document.querySelector('[data-preview="generation"]'),
    capacity: document.querySelector('[data-preview="capacity"]'),
    speed: document.querySelector('[data-preview="speed"]'),
    unit: document.querySelector('[data-preview="unit"]'),
  };

  const syncPreview = () => {
    visual.generation = readValue('ram_generation') || 'DDR4';
    visual.capacityTarget = Number(readValue('capacity_gb')) || 0;
    visual.speedTarget = Number(readValue('bus_speed_mhz')) || 0;
    visual.unit = readValue('unit_type') || 'Single';

    if (generationPreview) generationPreview.textContent = visual.generation;
    if (capacityPreview) capacityPreview.textContent = visual.capacityTarget ? String(visual.capacityTarget) : '—';
    if (speedPreview) speedPreview.textContent = visual.speedTarget ? String(visual.speedTarget) : '—';
    if (previewNodes.generation) previewNodes.generation.textContent = visual.generation;
    if (previewNodes.capacity) previewNodes.capacity.textContent = visual.capacityTarget ? `${visual.capacityTarget} GB` : '— GB';
    if (previewNodes.speed) previewNodes.speed.textContent = visual.speedTarget ? `${visual.speedTarget} MHz` : '— MHz';
    if (previewNodes.unit) previewNodes.unit.textContent = visual.unit;

    form?.querySelectorAll('[data-preset-for]').forEach((button) => {
      const active = readValue(button.dataset.presetFor) === button.dataset.value;
      button.setAttribute('aria-pressed', String(active));
    });
  };

  if (form) {
    form.addEventListener('input', syncPreview);
    form.addEventListener('change', syncPreview);

    form.querySelectorAll('[data-preset-for]').forEach((button) => {
      button.setAttribute('aria-pressed', 'false');
      button.addEventListener('click', () => {
        const field = form.elements.namedItem(button.dataset.presetFor);
        if (!field) return;
        field.value = button.dataset.value;
        field.dispatchEvent(new Event('input', { bubbles: true }));
        field.dispatchEvent(new Event('change', { bubbles: true }));
        field.focus();
      });
    });

    form.addEventListener('submit', (event) => {
      if (!form.reportValidity()) {
        event.preventDefault();
        return;
      }
      const submitButton = document.getElementById('submit-button');
      const submitLabel = submitButton?.querySelector('.submit-label');
      if (submitButton) {
        submitButton.setAttribute('aria-busy', 'true');
        submitLabel.textContent = 'Mengirim spesifikasi…';
      }
    });
  }
  syncPreview();

  const modelStatus = document.getElementById('model-status');
  modelStatus?.querySelector('[data-dismiss-status]')?.addEventListener('click', () => {
    modelStatus.hidden = true;
  });

  const canvases = [...document.querySelectorAll('.atom-canvas')];
  const orbitPatterns = {
    DDR3: { dash: [], rotation: 0 },
    DDR4: { dash: [4, 3], rotation: Math.PI / 8 },
    DDR5: { dash: [1, 4], rotation: Math.PI / 4 },
  };
  const electrons = [
    { label: 'DDR3', color: '#a8cfb2', offset: 0 },
    { label: 'DDR4', color: '#dcebb8', offset: 2.35 },
    { label: 'DDR5', color: '#b8f255', offset: 4.45 },
  ];
  const palette = { ink: '#0d2622', sage: '#86a897', lime: '#b8f255' };

  const drawAtom = (canvas, time, animate) => {
    const context = canvas.getContext('2d');
    if (!context) return;
    const bounds = canvas.getBoundingClientRect();
    if (!bounds.width || !bounds.height) return;

    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    const pixelWidth = Math.round(bounds.width * ratio);
    const pixelHeight = Math.round(bounds.height * ratio);
    if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
      canvas.width = pixelWidth;
      canvas.height = pixelHeight;
    }
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.clearRect(0, 0, bounds.width, bounds.height);

    const width = bounds.width;
    const height = bounds.height;
    const isHero = canvas.id === 'hero-atom';
    const pointerShiftX = isHero && visual.pointer ? (visual.pointer.x / width - .5) * 8 : 0;
    const pointerShiftY = isHero && visual.pointer ? (visual.pointer.y / height - .5) * 8 : 0;
    const centerX = width * .5 + pointerShiftX;
    const centerY = height * .48 + pointerShiftY;
    const scale = Math.min(width, height) * (isHero ? .33 : .34);
    const generation = orbitPatterns[visual.generation] || orbitPatterns.DDR4;
    const timeFactor = Math.min(Math.max(visual.speed, 0), 9000) / 6000;
    const orbitSpeed = .22 + timeFactor * .68;
    const orbitTilts = [0, Math.PI / 3, -Math.PI / 3];

    for (let orbit = 0; orbit < 3; orbit += 1) {
      const rotation = generation.rotation + orbitTilts[orbit];
      const radiusX = scale * (1.17 + orbit * .07);
      const radiusY = scale * (.48 + orbit * .035);
      context.save();
      context.translate(centerX, centerY);
      context.rotate(rotation);
      context.beginPath();
      context.ellipse(0, 0, radiusX, radiusY, 0, 0, Math.PI * 2);
      context.setLineDash(generation.dash);
      context.lineWidth = isHero ? 1.15 : .8;
      context.strokeStyle = isHero ? '#789d8a99' : '#c8e3d099';
      context.stroke();
      context.restore();

      const electron = electrons[orbit];
      const direction = orbit === 1 ? -1 : 1;
      const phase = electron.offset + (animate ? time * .00028 * orbitSpeed * direction : 0);
      const localX = Math.cos(phase) * radiusX;
      const localY = Math.sin(phase) * radiusY;
      const x = centerX + localX * Math.cos(rotation) - localY * Math.sin(rotation);
      const y = centerY + localX * Math.sin(rotation) + localY * Math.cos(rotation);
      const electronRadiusX = isHero ? 25 : 18;
      const electronRadiusY = isHero ? 15 : 11;

      context.save();
      context.translate(x, y);
      context.beginPath();
      context.ellipse(0, 0, electronRadiusX, electronRadiusY, 0, 0, Math.PI * 2);
      const electronFill = context.createRadialGradient(
        -electronRadiusX * .35, -electronRadiusY * .45, 1,
        0, 0, electronRadiusX * 1.25,
      );
      electronFill.addColorStop(0, '#ffffff');
      electronFill.addColorStop(.24, electron.color);
      electronFill.addColorStop(1, electron.color);
      context.fillStyle = electronFill;
      context.shadowColor = electron.color;
      context.shadowBlur = animate ? 13 : 3;
      context.fill();
      context.shadowBlur = 0;
      context.strokeStyle = '#ffffffc9';
      context.lineWidth = 1;
      context.stroke();
      context.fillStyle = palette.ink;
      context.font = `${isHero ? 9 : 6}px 'DM Mono', monospace`;
      context.textAlign = 'center';
      context.textBaseline = 'middle';
      context.fillText(electron.label, 0, .5);
      context.restore();
    }

    const capacityRatio = Math.min(Math.max(visual.capacity, 0), 1024) / 1024;
    const particleCount = Math.round(5 + Math.sqrt(capacityRatio) * 24);
    const coreRadius = scale * .48;
    const core = context.createRadialGradient(centerX - coreRadius * .35, centerY - coreRadius * .42, 1, centerX, centerY, coreRadius * 1.35);
    core.addColorStop(0, '#dff7b5');
    core.addColorStop(.35, '#79a987');
    core.addColorStop(1, '#285740');
    context.beginPath();
    context.arc(centerX, centerY, coreRadius, 0, Math.PI * 2);
    context.fillStyle = core;
    context.shadowColor = '#7bba8255';
    context.shadowBlur = isHero ? 22 : 10;
    context.fill();
    context.shadowBlur = 0;
    context.strokeStyle = '#e5f4dcbb';
    context.lineWidth = isHero ? 1.4 : 1;
    context.stroke();

    context.save();
    context.beginPath();
    context.arc(centerX, centerY, coreRadius * .84, 0, Math.PI * 2);
    context.clip();
    for (let index = 0; index < particleCount; index += 1) {
      const angle = (index / particleCount) * Math.PI * 2 + (animate ? time * .00006 : 0);
      const radius = coreRadius * (.18 + ((index * 37) % 70) / 100) * .72;
      const x = centerX + Math.cos(angle) * radius;
      const y = centerY + Math.sin(angle) * radius;
      context.beginPath();
      context.arc(x, y, index % 4 === 0 ? 1.8 : 1.2, 0, Math.PI * 2);
      context.fillStyle = index % 3 === 0 ? palette.lime : palette.sage;
      context.globalAlpha = .45 + ((index * 13) % 50) / 100;
      context.fill();
    }
    context.globalAlpha = 1;
    context.restore();

    context.beginPath();
    context.arc(centerX, centerY, coreRadius * .84, 0, Math.PI * 2);
    context.strokeStyle = '#ffffff38';
    context.lineWidth = 1;
    context.stroke();
    context.fillStyle = '#ffffff';
    context.font = `800 ${isHero ? 12 : 8}px Manrope, sans-serif`;
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.shadowColor = '#0d2622aa';
    context.shadowBlur = 3;
    context.fillText('RAM', centerX, centerY + 1);
    context.shadowBlur = 0;

    if (isHero && visual.pointer) {
      context.beginPath();
      context.arc(visual.pointer.x, visual.pointer.y, 13, 0, Math.PI * 2);
      context.strokeStyle = '#b8f25588';
      context.lineWidth = 1;
      context.stroke();
    }

    if (isHero) {
      visual.ripples = visual.ripples.filter((ripple) => time - ripple.started < 850);
      visual.ripples.forEach((ripple) => {
        const progress = Math.min((time - ripple.started) / 850, 1);
        context.beginPath();
        context.arc(ripple.x, ripple.y, 8 + progress * 36, 0, Math.PI * 2);
        context.strokeStyle = `rgba(184, 242, 85, ${.55 * (1 - progress)})`;
        context.lineWidth = 1.5;
        context.stroke();
      });
    }
  };

  let animationFrame = 0;
  const render = (time = performance.now()) => {
    animationFrame = 0;
    if (reducedMotion.matches) {
      visual.capacity = visual.capacityTarget;
      visual.speed = visual.speedTarget;
      canvases.forEach((canvas) => drawAtom(canvas, time, false));
      return;
    }

    if (time - visual.lastFrame >= 33) {
      visual.capacity += (visual.capacityTarget - visual.capacity) * .08;
      visual.speed += (visual.speedTarget - visual.speed) * .08;
      canvases.forEach((canvas) => drawAtom(canvas, time, true));
      visual.lastFrame = time;
    }
    if (!document.hidden) animationFrame = window.requestAnimationFrame(render);
  };

  const refreshVisual = () => {
    if (animationFrame) window.cancelAnimationFrame(animationFrame);
    animationFrame = 0;
    render(performance.now());
  };

  canvases.forEach((canvas) => {
    if (canvas.id !== 'hero-atom') return;
    canvas.addEventListener('pointermove', (event) => {
      const bounds = canvas.getBoundingClientRect();
      visual.pointer = { x: event.clientX - bounds.left, y: event.clientY - bounds.top };
    });
    canvas.addEventListener('pointerleave', () => { visual.pointer = null; });
    canvas.addEventListener('click', (event) => {
      const bounds = canvas.getBoundingClientRect();
      visual.ripples.push({ x: event.clientX - bounds.left, y: event.clientY - bounds.top, started: performance.now() });
      visual.ripples = visual.ripples.slice(-3);
      refreshVisual();
    });
  });

  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(refreshVisual);
    canvases.forEach((canvas) => observer.observe(canvas));
  } else {
    window.addEventListener('resize', refreshVisual, { passive: true });
  }
  reducedMotion.addEventListener?.('change', refreshVisual);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && animationFrame) {
      window.cancelAnimationFrame(animationFrame);
      animationFrame = 0;
    } else if (!document.hidden) {
      refreshVisual();
    }
  });
  refreshVisual();

  const animateNumber = (element, target, formatter) => {
    if (reducedMotion.matches || !Number.isFinite(target)) {
      element.textContent = formatter(target);
      return;
    }
    const start = performance.now();
    const duration = 700;
    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - ((1 - progress) ** 3);
      element.textContent = formatter(target * eased);
      if (progress < 1) window.requestAnimationFrame(tick);
    };
    window.requestAnimationFrame(tick);
  };

  const renderRate = async () => {
    const endpoint = '/api/exchange-rate';
    const status = document.getElementById('rate-status');
    const idrResult = document.getElementById('idr-result');
    const rateNote = document.getElementById('rate-note');
    const price = document.querySelector('[data-price-usd]');
    const usd = price ? Number(price.dataset.priceUsd) : null;
    const usdFormatter = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });

    if (price && Number.isFinite(usd)) animateNumber(price, usd, (value) => usdFormatter.format(value));

    try {
      const response = await fetch(endpoint, { headers: { Accept: 'application/json' } });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Kurs Rupiah belum tersedia.');
      const rate = Number(data.rate);
      if (!Number.isFinite(rate) || rate <= 0) throw new Error('Data kurs Rupiah tidak valid.');
      const formatter = new Intl.NumberFormat('id-ID', {
        style: 'currency', currency: 'IDR', maximumFractionDigits: 0,
      });
      if (status) {
        status.replaceChildren();
        const pulse = document.createElement('span');
        pulse.className = 'rate-pulse';
        pulse.setAttribute('aria-hidden', 'true');
        const message = document.createElement('span');
        message.textContent = `1 USD = ${formatter.format(rate)} · ${data.date}`;
        status.append(pulse, message);
      }
      if (price && idrResult && Number.isFinite(usd)) {
        animateNumber(idrResult, usd * rate, (value) => formatter.format(value));
        if (rateNote) {
          rateNote.textContent = `Kurs referensi ${data.date} · ${data.source}${data.cached ? ' · cache' : ''}`;
        }
      }
    } catch (error) {
      const message = 'Kurs Rupiah belum tersedia. Harga USD tetap ditampilkan.';
      if (status) {
        status.textContent = message;
        status.classList.add('is-error');
      }
      if (idrResult) idrResult.textContent = 'Konversi Rupiah belum tersedia.';
      if (rateNote) rateNote.textContent = message;
    }
  };

  renderRate();
})();
