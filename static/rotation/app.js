function getCookie(name) {
  const cookieValue = document.cookie
    .split('; ')
    .find((row) => row.startsWith(name + '='));
  return cookieValue ? decodeURIComponent(cookieValue.split('=')[1]) : null;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function formatDate(dateString) {
  if (!dateString) return '—';
  return dateString;
}

function renderEntries(entries) {
  if (!entries.length) {
    return `
      <tr class="empty-state">
        <td colspan="4">
          <div class="empty-message">
            <div class="empty-icon">👥</div>
            <div>No personnel available for this rotation.</div>
            <div class="empty-hint">Staff can assign available personnel from the admin dashboard.</div>
          </div>
        </td>
      </tr>
    `;
  }

  return entries.map((entry) => `
      <tr class="personnel-row">
        <td class="col-person">
          <div class="person-info">
            <div class="person-name fw-semibold">${escapeHtml(entry.name)}</div>
          </div>
        </td>
        <td class="col-tech">
          <span class="tech-badge">${escapeHtml(entry.technology)}</span>
        </td>
        <td class="col-primary">
          <span class="number-badge primary">${escapeHtml(entry.primary_number)}</span>
        </td>
        <td class="col-backup">
          <div class="backup-info">
            <div class="backup-name">${escapeHtml(entry.backup_name || '-')}</div>
            <div class="backup-number">${escapeHtml(entry.backup_number || '-')}</div>
          </div>
        </td>
      </tr>
    `).join('');
}

function renderPreviewList(entries) {
  if (!entries.length) return '<div class="text-secondary small p-3 text-center">No personnel assigned yet.</div>';

  return entries.map((entry) => {
    const initial = entry.name ? entry.name.charAt(0).toUpperCase() : '?';
    return `
    <div class="person-card">
      <div class="person-card-header">
        <div class="person-avatar">${escapeHtml(initial)}</div>
        <div class="person-info-compact">
          <div class="person-name">${escapeHtml(entry.name)}</div>
          <div class="person-tech">${escapeHtml(entry.technology)}</div>
        </div>
      </div>
      <div class="person-card-body">
        <div class="contact-row">
          <span class="contact-label">Primary</span>
          <span class="contact-value primary">${escapeHtml(entry.primary_number) || '-'}</span>
        </div>
        <div class="contact-row">
          <span class="contact-label">Backup</span>
          <div class="contact-value">
            <span class="backup-name">${escapeHtml(entry.backup_name) || '-'}</span>
            <span class="backup-num">${escapeHtml(entry.backup_number) || '-'}</span>
          </div>
        </div>
      </div>
    </div>
  `}).join('');
}

function renderFeedback(container, type, title, details = []) {
  if (!container) return;

  const detailsMarkup = details.length
    ? `<ul class="mb-0 mt-2 ps-3">${details.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>`
    : '';

  container.innerHTML = `
    <div class="alert alert-${type} border-0 rounded-4 shadow-sm mb-0">
      <div class="fw-semibold">${escapeHtml(title)}</div>
      ${detailsMarkup}
    </div>
  `;
}

function clearFeedback(container) {
  if (container) container.innerHTML = '';
}

async function parseResponseBody(response) {
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return response.json();
  }

  const text = await response.text();
  return { __html: text };
}

function updateRotationUI(root, payload) {
  const title = root.querySelector('[data-rotation-title]');
  const dates = root.querySelector('[data-rotation-dates]');
  const total = root.querySelector('[data-metric-total]');
  const count = root.querySelector('[data-rotation-count]');
  const tableBody = root.querySelector('#rotation-table-body');
  const previewList = root.querySelector('[data-preview-list]');

  if (title) title.textContent = payload.title;

  // Update date range with new pill format
  if (dates) {
    if (payload.start_date) {
      dates.innerHTML = `
        <span class="date-icon">📅</span>
        <span class="date-text">${formatDate(payload.start_date)} – ${formatDate(payload.end_date)}</span>
      `;
    } else {
      dates.innerHTML = '<span class="date-text text-muted">No schedule published yet</span>';
    }
  }

  // Only show total (all displayed entries are available)
  if (total) total.textContent = payload.metrics.total;
  if (count) count.textContent = `${payload.metrics.total} people on duty`;
  if (tableBody) tableBody.innerHTML = renderEntries(payload.entries);
  if (previewList) previewList.innerHTML = renderPreviewList(payload.entries);
}

async function refreshRotation(root) {
  const endpoint = root.dataset.rotationEndpoint;
  if (!endpoint) return;

  try {
    const response = await fetch(endpoint, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
    if (!response.ok) return;
    const payload = await response.json();
    updateRotationUI(root, payload);
    document.dispatchEvent(new CustomEvent('rotation:updated', { detail: payload }));
  } catch (error) {
    console.warn('Rotation refresh failed', error);
  }
}

function initPublicBoard() {
  const root = document.querySelector('[data-rotation-shell="public"]');
  if (!root) return;

  refreshRotation(root);
  window.setInterval(() => refreshRotation(root), 10000);
}

function refreshAllRotationRoots() {
  document.querySelectorAll('[data-rotation-shell]').forEach((root) => {
    refreshRotation(root);
  });
}

function initDashboard() {
  const form = document.querySelector('[data-dashboard-form]');
  if (!form) return;

  const feedback = document.getElementById('dashboard-feedback');
  const addRowButton = document.querySelector('[data-add-row]');
  const formsetBody = document.querySelector('[data-formset-body]');
  const totalFormsInput = document.querySelector('input[name$="TOTAL_FORMS"]');
  const emptyTemplate = document.getElementById('empty-form-template');

  // Build delete endpoint URL from template (contains placeholder "0")
  const deleteEndpointTemplate = form.dataset.deleteEndpoint || '';

  if (addRowButton && formsetBody && totalFormsInput && emptyTemplate) {
    addRowButton.addEventListener('click', () => {
      // Ensure indices are contiguous before adding
      reindexFormset();
      const currentIndex = Number(totalFormsInput.value);
      const markup = emptyTemplate.innerHTML.replaceAll('__prefix__', String(currentIndex));
      formsetBody.insertAdjacentHTML('beforeend', markup);
      totalFormsInput.value = String(currentIndex + 1);
      const newRow = formsetBody.lastElementChild;
      // Auto-fill order number: max existing order + 1
      autoFillOrder(newRow);
      // Attach delete handlers to new row
      attachDeleteHandlers(newRow);
    });
  }

  function autoFillOrder(row) {
    const orderInput = row.querySelector('.col-order input');
    if (!orderInput) return;
    const allOrderInputs = formsetBody.querySelectorAll('.form-row .col-order input');
    let maxOrder = 0;
    allOrderInputs.forEach((input) => {
      const val = parseInt(input.value, 10);
      if (!isNaN(val) && val > maxOrder) maxOrder = val;
    });
    orderInput.value = maxOrder > 0 ? maxOrder : 1;
  }

  // Attach delete handlers to all rows
  function attachDeleteHandlers(row) {
    const deleteBtn = row.querySelector('[data-delete-row]');
    const rowId = row.dataset.rowId;
    if (!deleteBtn) return;

    deleteBtn.addEventListener('click', async (e) => {
      e.preventDefault();
      e.stopPropagation();

      // New rows (no DB id): remove immediately from DOM
      if (rowId === 'new' || !rowId) {
        row.remove();
        reindexFormset();
        return;
      }

      // Existing rows: delete via dedicated AJAX endpoint
      deleteBtn.disabled = true;
      row.classList.add('deleting');
      const numericId = parseInt(rowId, 10);
      if (isNaN(numericId)) {
        row.classList.remove('deleting');
        deleteBtn.disabled = false;
        return;
      }
      const endpoint = deleteEndpointTemplate.replace('/0/', `/${numericId}/`);
      try {
        const response = await fetch(endpoint, {
          method: 'POST',
          headers: {
            'X-Requested-With': 'XMLHttpRequest',
            'X-CSRFToken': getCookie('csrftoken') || '',
          },
        });
        const payload = await parseResponseBody(response);
        if (response.ok && payload.status === 'ok') {
          row.remove();
          reindexFormset();
          renderFeedback(feedback, 'success', 'Person deleted.');
          updateRotationUI(document, payload.week);
          refreshAllRotationRoots();
          const updated = document.querySelector('[data-rotation-updated]');
          if (updated && payload.week && payload.week.updated_at) {
            updated.textContent = payload.week.updated_at;
          }
        } else {
          row.classList.remove('deleting');
          deleteBtn.disabled = false;
          renderFeedback(feedback, 'danger', 'Delete failed. Please try again.');
        }
      } catch (err) {
        console.error(err);
        row.classList.remove('deleting');
        deleteBtn.disabled = false;
        renderFeedback(feedback, 'danger', 'Delete failed. Check your connection.');
      }
    });
  }

  // Attach handlers to existing rows
  document.querySelectorAll('.form-row').forEach(attachDeleteHandlers);

  // Pre-submit: remove empty dynamically-added rows to prevent 400 validation errors
  function cleanupEmptyRows() {
    if (!formsetBody || !totalFormsInput) return;
    formsetBody.querySelectorAll('.form-row[data-row-id="new"]').forEach((row) => {
      const nameInput = row.querySelector('input[name*="-name"]');
      const hasData = nameInput && nameInput.value.trim() !== '';
      if (!hasData) {
        row.remove();
      }
    });
  }

  // Re-index all form rows so Django receives contiguous indices (0, 1, 2...)
  function reindexFormset() {
    if (!formsetBody || !totalFormsInput) return;
    const rows = formsetBody.querySelectorAll('.form-row');
    rows.forEach((row, index) => {
      row.querySelectorAll('input, select, textarea').forEach((input) => {
        if (input.name) {
          input.name = input.name.replace(/^entries-\d+-/, `entries-${index}-`);
        }
        if (input.id) {
          input.id = input.id.replace(/^id_entries-\d+-/, `id_entries-${index}-`);
        }
      });
    });
    totalFormsInput.value = String(rows.length);
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearFeedback(feedback);

    // Remove empty dynamically-added rows before submission
    cleanupEmptyRows();
    // Ensure form indices are contiguous for Django formset processing
    reindexFormset();

    try {
      const response = await fetch(form.action || window.location.href, {
        method: 'POST',
        body: new FormData(form),
        headers: {
          'X-Requested-With': 'XMLHttpRequest',
          'X-CSRFToken': getCookie('csrftoken') || '',
        },
      });

      const payload = await parseResponseBody(response);

      if (payload.__html) {
        if (response.status === 403) {
          renderFeedback(feedback, 'danger', 'Your session expired or CSRF validation failed. Please refresh and try again.');
          return;
        }
        if (response.redirected || payload.__html.includes('login')) {
          renderFeedback(feedback, 'warning', 'You need to sign in again before saving changes.');
          return;
        }
        renderFeedback(feedback, 'warning', 'The server returned a non-JSON response. Please try again or reload the page.');
        return;
      }

      if (!response.ok) {
        const details = [];
        if (Array.isArray(payload.week_errors)) details.push(...payload.week_errors);
        if (Array.isArray(payload.formset_errors)) details.push(...payload.formset_errors);
        if (Array.isArray(payload.entry_errors)) {
          payload.entry_errors.forEach((rowErrors) => {
            if (Array.isArray(rowErrors)) details.push(...rowErrors);
          });
        }
        renderFeedback(feedback, 'danger', 'Please fix the highlighted errors.', details);
        return;
      }

      renderFeedback(feedback, 'success', 'Rotation saved successfully.');
      updateRotationUI(document, payload.week);
      refreshAllRotationRoots();

      const updated = document.querySelector('[data-rotation-updated]');
      if (updated) updated.textContent = payload.week.updated_at;
    } catch (error) {
      console.error(error);
      renderFeedback(feedback, 'warning', 'Unable to save right now. Check your session and try again.');
    }
  });

  document.addEventListener('rotation:updated', (event) => {
    if (event.detail) updateRotationUI(document, event.detail);
  });

  window.setInterval(() => {
    refreshAllRotationRoots();
  }, 12000);
}

document.addEventListener('DOMContentLoaded', () => {
  initPublicBoard();
  initDashboard();
});
