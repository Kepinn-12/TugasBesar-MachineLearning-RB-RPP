(() => {
  const form = document.querySelector('#ram-form');
  if (!form) return;

  const fields = Array.from(form.querySelectorAll('input[name], select[name]'));
  const brand = form.elements.namedItem('brand');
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
      ? 'Pilih merek dari daftar saran yang muncul saat kamu mengetik.' : '');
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
      ? `${main[0] || 'Merek belum dipilih'} · ${main[1] || 'Generasi belum dipilih'} · ${main[2] ? `${main[2]} GB` : 'Kapasitas belum diisi'}`
      : 'Belum ada spesifikasi';
    const details = {
      bus_speed_mhz: value('bus_speed_mhz') ? `${value('bus_speed_mhz')} MHz` : '—',
      condition: selectedText('condition'),
      unit_type: selectedText('unit_type'),
      is_bulk_server: selectedText('is_bulk_server'),
    };
    for (const [name, text] of Object.entries(details)) {
      document.querySelector(`[data-summary="${name}"]`).textContent = text;
    }
  }

  function clearOldPrice() {
    if (!hasPrice || priceCleared) return;
    document.querySelectorAll('[data-price]').forEach(node => { node.textContent = '—'; });
    notice.textContent = 'Spesifikasi berubah. Klik Cek estimasi untuk menghitung ulang.';
    priceCleared = true;
  }

  function hideErrors() {
    form.querySelector('[data-form-errors]')?.remove();
  }

  // The buttons also work through Flask when JavaScript is unavailable.
  form.querySelectorAll('.form-tools button').forEach(button => {
    button.addEventListener('click', event => {
      event.preventDefault();
      const useExample = button.value === 'example';
      fields.forEach(field => { field.value = useExample ? example[field.name] ?? '' : ''; });
      closeBrands();
      updateBrandValidity();
      updateSummary();
      clearOldPrice();
      hideErrors();
      if (!hasPrice) {
        notice.textContent = 'Model sedang disiapkan. Estimasi akan tersedia setelah model pilihan tim selesai dihubungkan.';
      }
      showFeedback(useExample
        ? 'Contoh dari dataset sudah diisi. Kamu bisa mengubahnya sebelum mengecek estimasi.'
        : 'Semua isian sudah dikosongkan.');
    });
  });

  form.addEventListener('input', () => {
    updateBrandValidity();
    updateSummary();
    clearOldPrice();
    showFeedback('');
  });
  form.addEventListener('change', () => {
    updateSummary();
    clearOldPrice();
  });
  updateBrandValidity();
  updateSummary();
})();
