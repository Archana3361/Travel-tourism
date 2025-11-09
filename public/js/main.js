document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('bookingForm');
  const message = document.getElementById('message');

  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();

      const booking = {
        name: document.getElementById('name').value,
        email: document.getElementById('email').value,
        destination: document.getElementById('destination').value,
        travel_date: document.getElementById('travel_date').value || null
      };

      try {
        const res = await fetch('/api/booking', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(booking)
        });

        const result = await res.json();

        if (result.success) {
          message.innerHTML = `<p style="color: green;">Booking confirmed! ID: ${result.booking_id}</p>`;
          form.reset();
        } else {
          message.innerHTML = `<p style="color: red;">Error: ${result.error}</p>`;
        }
      } catch (err) {
        message.innerHTML = `<p style="color: red;">Network error. Try again.</p>`;
      }
    });
  }
});
// ===== BOOKING PAGE LOGIC (Add to main.js) =====

// ===== BOOKING PAGE: FULL LOGIC + POP-UP =====

document.addEventListener('DOMContentLoaded', () => {
  const bookingForm = document.getElementById('bookingForm');
  const selectedDest = document.getElementById('selectedDest');
  const destImg = document.getElementById('destImg');
  const destName = document.getElementById('destName');
  const destPriceText = document.getElementById('destPriceText');

  if (!bookingForm) return;

  // Destination Data
  const destinations = {
    'Bali': { img: 'images/bali.jpg', price: 999, full: 'Bali, Indonesia' },
    'Paris': { img: 'images/paris.jpg', price: 1299, full: 'Paris, France' },
    'Tokyo': { img: 'images/tokyo.jpg', price: 1499, full: 'Tokyo, Japan' },
    'New York': { img: 'images/newyork.jpg', price: 1199, full: 'New York, USA' },
    'Santorini': { img: 'images/santorini.jpg', price: 1399, full: 'Santorini, Greece' },
    'Machu Picchu': { img: 'images/machupicchu.jpg', price: 1599, full: 'Machu Picchu, Peru' }
  };

  // Pre-fill from localStorage
  const saved = localStorage.getItem('selectedDestination');
  if (saved && destinations[saved]) {
    const data = destinations[saved];
    document.getElementById('destination').value = data.full;
    updatePreview(data);
  }

  // Live search
  document.getElementById('destination').addEventListener('input', function() {
    const input = this.value.trim().toLowerCase();
    let matched = false;

    for (const [key, data] of Object.entries(destinations)) {
      if (input.includes(key.toLowerCase()) || data.full.toLowerCase() === input) {
        updatePreview(data);
        matched = true;
        break;
      }
    }

    if (!matched && input) {
      destImg.src = '../images/hero.jpg';
      destName.textContent = input;
      destPriceText.innerHTML = 'Custom package — we’ll create it!';
      document.getElementById('basePrice').textContent = '$1,199';
      selectedDest.style.display = 'flex';
      updateTotal();
    } else if (!input) {
      selectedDest.style.display = 'none';
    }
  });

  function updatePreview(data) {
    destImg.src = data.img;
    destName.textContent = data.full;
    destPriceText.innerHTML = `Package starting from <strong>$${data.price}</strong>`;
    document.getElementById('basePrice').textContent = `$${data.price}`;
    selectedDest.style.display = 'flex';
    updateTotal();
  }

  // Date validation
  const today = new Date().toISOString().split('T')[0];
  const travelDate = document.getElementById('travel_date');
  const returnDate = document.getElementById('return_date');
  travelDate.min = today;
  returnDate.min = today;
  travelDate.addEventListener('change', () => returnDate.min = travelDate.value);

  // Price calculator
  document.getElementById('guests').addEventListener('change', updateTotal);
  function updateTotal() {
    const base = parseInt(document.getElementById('basePrice').textContent.replace('$', '')) || 999;
    const guests = parseInt(document.getElementById('guests').value) || 1;
    const guestPrice = guests > 1 ? Math.round(base * 0.8 * (guests - 1)) : 0;
    const total = base + guestPrice + 89;

    document.getElementById('guestCount').textContent = guests;
    document.getElementById('guestPrice').textContent = `$${guestPrice}`;
    document.getElementById('totalPrice').textContent = `$${total}`;
  }

  // === SUCCESS POP-UP ===
  const modalHTML = `
    <div class="booking-success-modal" id="bookingModal">
      <div class="booking-modal-content">
        <div class="booking-modal-icon">Success</div>
        <h3>Booking Confirmed!</h3>
        <p>Your trip is secured. We'll contact you within 24 hours.</p>
        <button class="close-booking-btn">Close</button>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);

  const modal = document.getElementById('bookingModal');
  const closeBtn = modal.querySelector('.close-booking-btn');

  const showModal = () => modal.classList.add('show');
  const hideModal = () => modal.classList.remove('show');

  closeBtn.addEventListener('click', hideModal);
  modal.addEventListener('click', (e) => { if (e.target === modal) hideModal(); });

  // Form Submit
  bookingForm.addEventListener('submit', function(e) {
    e.preventDefault();
    const btn = this.querySelector('button');
    const original = btn.innerHTML;
    btn.innerHTML = 'Processing...';
    btn.disabled = true;

    setTimeout(() => {
      bookingForm.reset();
      btn.innerHTML = original;
      btn.disabled = false;
      showModal();
      setTimeout(hideModal, 4000);
    }, 1000);
  });
});
// ===== CONTACT PAGE LOGIC =====

// ===== CONTACT PAGE: FULL LOGIC =====

document.addEventListener('DOMContentLoaded', () => {
  const contactForm = document.getElementById('contactForm');
  const mapDiv = document.getElementById('map');

  if (!contactForm || !mapDiv) return;

  // === LEAFLET MAP ===
  const map = L.map('map').setView([51.505, -0.09], 13);
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap'
  }).addTo(map);

  L.marker([51.5, -0.09])
    .addTo(map)
    .bindPopup('<b>Travel & Tourism HQ</b><br>London, UK')
    .openPopup();

  // === SUCCESS MODAL ===
  const modalHTML = `
    <div class="success-modal" id="successModal">
      <div class="modal-content">
        <div class="modal-icon">Success</div>
        <h3>Message Sent!</h3>
        <p>We'll reply within 24 hours. Thank you!</p>
        <button class="close-modal-btn">Close</button>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', modalHTML);

  const modal = document.getElementById('successModal');
  const closeBtn = modal.querySelector('.close-modal-btn');

  const showModal = () => {
    modal.classList.add('show');
  };

  const hideModal = () => {
    modal.classList.remove('show');
  };

  closeBtn.addEventListener('click', hideModal);
  modal.addEventListener('click', (e) => {
    if (e.target === modal) hideModal();
  });

  // === FORM SUBMIT ===
  contactForm.addEventListener('submit', function(e) {
    e.preventDefault();

    const submitBtn = this.querySelector('button');
    const original = submitBtn.innerHTML;
    submitBtn.innerHTML = 'Sending...';
    submitBtn.disabled = true;

    setTimeout(() => {
      contactForm.reset();
      submitBtn.innerHTML = original;
      submitBtn.disabled = false;

      showModal();

      // Auto-hide after 4s
      setTimeout(hideModal, 4000);
    }, 1000);
  });
});