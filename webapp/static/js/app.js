(() => {
  const modal = document.getElementById('welcome-modal');
  const form = document.getElementById('prediction-form');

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
          form?.querySelector('select')?.focus();
        }
      });
    });

    modal.addEventListener('click', (event) => {
      if (event.target === modal) {
        dismissModal();
      }
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && !modal.hidden) {
        dismissModal();
      }
    });
  }

  const renderRate = async () => {
    const endpoint = '/api/exchange-rate';
    const status = document.getElementById('rate-status');
    const idrResult = document.getElementById('idr-result');
    const rateNote = document.getElementById('rate-note');
    const price = document.querySelector('[data-price-usd]');

    try {
      const response = await fetch(endpoint, { headers: { Accept: 'application/json' } });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Kurs belum tersedia.');

      const formatter = new Intl.NumberFormat('id-ID', {
        style: 'currency', currency: 'IDR', maximumFractionDigits: 0,
      });
      if (status) {
        status.innerHTML = `<span class="rate-pulse"></span><span>1 USD = ${formatter.format(data.rate)} · ${data.date}</span>`;
      }
      if (price && idrResult) {
        idrResult.textContent = formatter.format(Number(price.dataset.priceUsd) * data.rate);
        if (rateNote) {
          rateNote.textContent = `Kurs referensi ${data.date} · ${data.source}${data.cached ? ' · cache' : ''}`;
        }
      }
    } catch (error) {
      if (status) status.textContent = 'Kurs terbaru belum tersedia. Coba muat ulang nanti.';
      if (idrResult) idrResult.textContent = 'Konversi Rupiah belum tersedia.';
      if (rateNote) rateNote.textContent = 'Harga prediksi USD tetap ditampilkan.';
    }
  };

  if (form) {
    form.addEventListener('submit', (event) => {
      if (!form.reportValidity()) event.preventDefault();
    });
  }

  renderRate();
})();
