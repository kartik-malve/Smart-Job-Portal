// Bookmark (save job) via fetch/AJAX
document.addEventListener('click', async (e) => {
  const btn = e.target.closest('[data-save-job]');
  if (btn) {
    e.preventDefault();
    const csrf = document.querySelector('meta[name=csrf]').content;
    const r = await fetch(btn.dataset.url, {method: 'POST', headers: {'X-CSRFToken': csrf, 'X-Requested-With': 'XMLHttpRequest'}});
    if (r.ok) { const d = await r.json(); btn.innerHTML = d.saved ? '&#9733; Saved' : '&#9734; Save'; btn.classList.toggle('btn-warning', d.saved); btn.classList.toggle('btn-outline-secondary', !d.saved); }
  }
  if (e.target.closest('[data-toggle-sidebar]')) document.querySelector('.sidebar').classList.toggle('open');
});
// Live unread-notification badge
(async function poll() {
  const el = document.getElementById('notif-count'); if (!el) return;
  try { const r = await fetch(el.dataset.url); if (r.ok) { const d = await r.json(); el.textContent = d.unread; el.classList.toggle('d-none', d.unread === 0); } } catch (e) {}
  setTimeout(poll, 30000);
})();
