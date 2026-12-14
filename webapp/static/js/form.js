(() => {
  const form = document.querySelector('#ram-form');
  if (!form) return;

  const fields = Array.from(form.querySelectorAll('input[name], select[name]'));
  const brand = form.elements.namedItem('brand');
  const model = form.elements.namedItem('model');
  const modelLabels = new Map(Array.from(model.options, option => [option.value, option.textContent.trim()]));
  modelLabels.delete('');
  const allowedBrands = new Set(Array.from(document.querySelectorAll('#brand-options option'), option => option.value));
  const example = JSON.parse(document.querySelector('#example-values').textContent);
  const feedback = document.querySelector('#form-feedback');
  const notice = document.querySelector('[data-result-notice]');
  const hasPrice = Array.from(document.querySelectorAll('[data-price]')).some(node => node.textContent.trim() !== '—');
  let priceCleared = false;
  const matches = document.querySelector('#brand-matches');
  const emptyMatches = document.querySelector('#brand-empty');
  let visibleBrands = [];
  let activeIndex = -1;
  const predictButton = form.querySelector('[data-predict-button]');
  const submitLabel = predictButton.querySelector('[data-submit-label]');
  const touched = new Set(fields.filter(field => field.getAttribute('aria-invalid') === 'true').map(field => field.name));
  let busy = false;
  // Native browser validation remains available when JavaScript is disabled.
  form.noValidate = true;

  function fieldMessage(field) {
    const value = field.value.trim();
    const messages = {
      ram_generation: 'Pilih generasi RAM.', brand: 'Pilih brand dari daftar saran.',
      condition: 'Pilih kondisi barang.', unit_type: 'Pilih jenis paket.',
      type: 'Pilih jenis modul RAM.',
      is_bulk_server: 'Pilih kategori bulk / server.',
      model: 'Pilih model prediksi.',
    };
    if (field.type === 'number') {
      const number = Number(value);
      if (!value || field.validity.badInput || !Number.isFinite(number) || !Number.isInteger(number) || number <= 0) {
        return `${field.name === 'capacity_gb' ? 'Kapasitas' : 'Kecepatan'} harus berupa bilangan bulat lebih besar dari nol.`;
      }
    } else if (!value || (field === brand && !allowedBrands.has(value))) {
      return messages[field.name];
    }
    return '';
  }

  function validateField(field) {
    const message = fieldMessage(field);
    const error = form.querySelector(`[data-field-error="${field.name}"]`);
    error.textContent = message;
    error.hidden = !message;
    field.setAttribute('aria-invalid', String(Boolean(message)));
    return !message;
  }

  function setBusy(value) {
    busy = value;
    form.setAttribute('aria-busy', String(value));
    predictButton.setAttribute('aria-busy', String(value));
    predictButton.disabled = value;
    form.querySelectorAll('.form-tools button').forEach(button => { button.disabled = value; });
    submitLabel.textContent = value ? 'Menghitung…' : 'Cek estimasi';
  }

  form.addEventListener('submit', event => {
    if (busy) { event.preventDefault(); return; }
    const invalid = fields.filter(field => { touched.add(field.name); return !validateField(field); });
    if (invalid.length) {
      event.preventDefault();
      showFeedback('Periksa kolom yang ditandai sebelum melanjutkan.');
      invalid[0].focus();
      return;
    }
    closeBrands();
    setBusy(true);
    showFeedback('Menghitung estimasi, mohon tunggu.');
  });
  // Restore the button when returning through browser back/forward cache.
  window.addEventListener('pageshow', () => setBusy(false));
  fields.forEach(field => field.addEventListener('blur', () => {
    if (field.value || touched.has(field.name)) {
      touched.add(field.name);
      validateField(field);
    }
  }));

  // Use our own suggestions so they also appear in embedded browsers.
  brand.removeAttribute('list');
  brand.setAttribute('role', 'combobox');
  brand.setAttribute('aria-autocomplete', 'list');
  brand.setAttribute('aria-controls', 'brand-matches');
  brand.setAttribute('aria-expanded', 'false');

  function closeBrands() {
    matches.hidden = true;
    emptyMatches.hidden = true;
    brand.setAttribute('aria-expanded', 'false');
    brand.removeAttribute('aria-activedescendant');
    activeIndex = -1;
  }

  function showBrands() {
    const query = brand.value.trim().toLocaleLowerCase();
    visibleBrands = Array.from(allowedBrands).filter(name => name.toLocaleLowerCase().includes(query));
    matches.replaceChildren();
    matches.scrollTop = 0;
    activeIndex = -1;
    brand.removeAttribute('aria-activedescendant');
    visibleBrands.forEach((name, index) => {
      const item = document.createElement('li');
      item.id = `brand-match-${index}`;
      item.setAttribute('role', 'option');
      item.setAttribute('aria-selected', 'false');
      item.textContent = name;
      item.addEventListener('pointerdown', event => event.preventDefault());
      item.addEventListener('click', event => {
        event.preventDefault();
        chooseBrand(index);
      });
      matches.append(item);
    });
    matches.hidden = visibleBrands.length === 0;
    emptyMatches.hidden = visibleBrands.length !== 0;
    brand.setAttribute('aria-expanded', String(visibleBrands.length > 0));
  }

  function chooseBrand(index) {
    brand.value = visibleBrands[index];
    closeBrands();
    updateBrandValidity();
    if (touched.has('brand')) validateField(brand);
    updateSummary();
    clearOldPrice();
    showFeedback('');
  }

  brand.addEventListener('focus', showBrands);
  brand.addEventListener('click', showBrands);
  brand.addEventListener('input', showBrands);
  brand.addEventListener('blur', closeBrands);
  brand.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      event.preventDefault();
      closeBrands();
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (matches.hidden) showBrands();
      if (!visibleBrands.length) return;
      activeIndex = activeIndex < 0
        ? (event.key === 'ArrowDown' ? 0 : visibleBrands.length - 1)
        : (activeIndex + (event.key === 'ArrowDown' ? 1 : -1) + visibleBrands.length) % visibleBrands.length;
      Array.from(matches.children).forEach((item, index) => item.setAttribute('aria-selected', String(index === activeIndex)));
      const active = matches.children[activeIndex];
      brand.setAttribute('aria-activedescendant', active.id);
      active.scrollIntoView({ block: 'nearest' });
    } else if (event.key === 'Enter' && activeIndex >= 0 && !matches.hidden) {
      event.preventDefault();
      chooseBrand(activeIndex);
    }
  });

  function updateBrandValidity() {
    brand.setCustomValidity(brand.value && !allowedBrands.has(brand.value)
      ? 'Pilih brand dari daftar saran yang muncul saat kamu mengetik.' : '');
  }

  function showFeedback(message) {
    feedback.textContent = message;
    feedback.hidden = !message;
  }

  function selectedText(name) {
    const field = form.elements.namedItem(name);
    return field.value ? field.selectedOptions[0].textContent.trim() : '—';
  }

  function updateSummary() {
    const value = name => form.elements.namedItem(name).value;
    const main = [value('brand'), value('ram_generation'), value('capacity_gb')];
    document.querySelector('[data-summary-headline]').textContent = main.some(Boolean)
      ? `${main[0] || 'Brand belum dipilih'} · ${main[1] || 'Generasi belum dipilih'} · ${main[2] ? `${main[2]} GB` : 'Kapasitas belum diisi'}`
      : 'Belum ada spesifikasi';
    const details = {
      bus_speed_mhz: value('bus_speed_mhz') ? `${value('bus_speed_mhz')} MHz` : '—',
      condition: selectedText('condition'),
      unit_type: selectedText('unit_type'),
      type: selectedText('type'),
      is_bulk_server: selectedText('is_bulk_server'),
      model: selectedText('model'),
    };
    for (const [name, text] of Object.entries(details)) {
      document.querySelector(`[data-summary="${name}"]`).textContent = text;
    }
  }

  function clearOldPrice() {
    if (!hasPrice || priceCleared) return;
    document.querySelectorAll('[data-price]').forEach(node => { node.textContent = '—'; });
    notice.textContent = 'Isian berubah. Klik Cek estimasi untuk menghitung ulang.';
    priceCleared = true;
  }

  function hideErrors() {
    form.querySelector('[data-form-errors]')?.remove();
    touched.clear();
    fields.forEach(field => {
      field.setAttribute('aria-invalid', 'false');
      const error = form.querySelector(`[data-field-error="${field.name}"]`);
      error.hidden = true;
      error.textContent = '';
    });
  }

  // The buttons also work through Flask when JavaScript is unavailable.
  form.querySelectorAll('.form-tools button').forEach(button => {
    button.addEventListener('click', event => {
      event.preventDefault();
      const useExample = button.value === 'example';
      fields.forEach(field => {
        if (field !== model) field.value = useExample ? example[field.name] ?? '' : '';
      });
      closeBrands();
      updateBrandValidity();
      updateSummary();
      clearOldPrice();
      hideErrors();
      if (!hasPrice) {
        notice.textContent = 'Isi spesifikasi untuk melihat estimasi harga.';
      }
      showFeedback(useExample
        ? 'Contoh dari dataset sudah diisi. Kamu bisa mengubahnya sebelum mengecek estimasi.'
        : 'Isian spesifikasi sudah dikosongkan.');
    });
  });

  form.addEventListener('input', event => {
    updateBrandValidity();
    if (touched.has(event.target.name)) validateField(event.target);
    updateSummary();
    clearOldPrice();
    showFeedback('');
  });
  form.addEventListener('change', event => {
    if (touched.has(event.target.name)) validateField(event.target);
    updateSummary();
    clearOldPrice();
  });
  updateBrandValidity();
  updateSummary();

  // A small local history: no account, database, or extra API is required.
  const historySection = document.querySelector('.history-section');
  const historyList = document.querySelector('#history-list');
  const historyEmpty = document.querySelector('#history-empty');
  const historyStatus = document.querySelector('#history-status');
  const clearHistory = document.querySelector('#clear-history');
  const storageKey = 'rpps-predictions-v1';
  let history = [];

  function validRecord(record) {
    return record && typeof record.id === 'string' && typeof record.price_usd === 'string'
      && (record.price_idr === null || typeof record.price_idr === 'string')
      && Number.isFinite(Date.parse(record.created_at)) && record.inputs
      && fields.every(field => (['type', 'model'].includes(field.name) && record.inputs[field.name] == null)
        || ['string', 'number'].includes(typeof record.inputs[field.name]));
  }

  function storageMessage() {
    historyStatus.textContent = 'Riwayat belum bisa disimpan di browser ini. Form tetap bisa digunakan.';
    historyStatus.hidden = false;
  }

  try {
    const saved = JSON.parse(localStorage.getItem(storageKey) || '[]');
    history = Array.isArray(saved) ? saved.filter(validRecord).slice(0, 5) : [];
  } catch { storageMessage(); }

  function saveHistory() {
    try { localStorage.setItem(storageKey, JSON.stringify(history)); }
    catch { storageMessage(); }
  }

  function renderHistory() {
    historySection.hidden = false;
    historyList.replaceChildren();
    historyEmpty.hidden = history.length > 0;
    clearHistory.hidden = history.length === 0;
    history.forEach(record => {
      const item = document.createElement('li');
      const content = document.createElement('div');
      const title = document.createElement('p');
      title.className = 'history-title';
      const modelName = modelLabels.get(record.inputs.model);
      title.textContent = `${record.inputs.brand} · ${record.inputs.ram_generation} · ${record.inputs.capacity_gb} GB`
        + (modelName ? ` · ${modelName}` : '');
      const prices = document.createElement('p');
      prices.className = 'history-prices';
      prices.textContent = `${record.price_idr || 'Rupiah belum tersedia'} · ${record.price_usd}`;
      const date = document.createElement('p');
      date.className = 'history-date';
      date.textContent = new Date(record.created_at).toLocaleString('id-ID')
        + (record.rate_date ? ` · Kurs ${record.rate_date}` : '');
      content.append(title, prices, date);
      const reuse = document.createElement('button');
      reuse.type = 'button';
      reuse.className = 'button-secondary';
      reuse.textContent = 'Gunakan lagi';
      reuse.addEventListener('click', () => {
        fields.forEach(field => {
          if (field !== model || modelName) field.value = String(record.inputs[field.name] ?? '');
        });
        closeBrands();
        hideErrors();
        updateBrandValidity();
        updateSummary();
        clearOldPrice();
        showFeedback(fields.some(field => !field.value)
          ? 'Spesifikasi dari riwayat sudah diisi. Lengkapi kolom yang masih kosong sebelum mengecek estimasi.'
          : 'Spesifikasi dari riwayat sudah diisi. Klik Cek estimasi untuk menghitung dengan kurs terbaru yang tersedia.');
        form.scrollIntoView({ behavior: 'auto', block: 'start' });
      });
      item.append(content, reuse);
      historyList.append(item);
    });
  }

  const currentRecord = JSON.parse(document.querySelector('#history-record').textContent);
  if (validRecord(currentRecord)) {
    const latest = history[0];
    const sameResult = latest && JSON.stringify(latest.inputs) === JSON.stringify(currentRecord.inputs)
      && latest.price_usd === currentRecord.price_usd && latest.price_idr === currentRecord.price_idr
      && latest.rate_date === currentRecord.rate_date;
    if (!history.some(record => record.id === currentRecord.id) && !sameResult) {
      history = [currentRecord, ...history].slice(0, 5);
      saveHistory();
    }
  }
  clearHistory.addEventListener('click', () => {
    history = [];
    saveHistory();
    renderHistory();
    if (historyStatus.hidden) {
      historyStatus.textContent = 'Riwayat sudah dihapus.';
      historyStatus.hidden = false;
    }
  });
  renderHistory();
})();
