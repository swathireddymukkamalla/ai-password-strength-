/* FieldGuard Core JavaScript */

document.addEventListener('DOMContentLoaded', () => {
    initHeaderSearch();
    initOfflineDraftStorage();
});

// Toast notification helper
function showToast(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) return;

    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type === 'success' ? 'success' : (type === 'error' ? 'danger' : 'primary')} border-0 show`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    toastContainer.appendChild(toast);
    setTimeout(() => {
        toast.remove();
    }, 4000);
}

// Global Header Search
function initHeaderSearch() {
    const searchInput = document.getElementById('global-search-input');
    const dropdown = document.getElementById('global-search-results');
    if (!searchInput || !dropdown) return;

    let debounceTimer;
    searchInput.addEventListener('input', (e) => {
        clearTimeout(debounceTimer);
        const query = e.target.value.trim();

        if (query.length < 2) {
            dropdown.classList.remove('show');
            return;
        }

        debounceTimer = setTimeout(() => {
            fetch(`/api/search?q=${encodeURIComponent(query)}`)
                .then(res => res.json())
                .then(data => {
                    dropdown.innerHTML = '';
                    if (data.results && data.results.length > 0) {
                        data.results.forEach(item => {
                            const div = document.createElement('div');
                            div.className = 'search-result-item';
                            div.innerHTML = `
                                <div class="d-flex justify-content-between align-items-center">
                                    <strong>${item.title}</strong>
                                    <span class="badge bg-secondary">${item.type}</span>
                                </div>
                                <div class="small text-muted">${item.subtitle}</div>
                            `;
                            div.addEventListener('click', () => {
                                window.location.href = item.url;
                            });
                            dropdown.appendChild(div);
                        });
                        dropdown.classList.add('show');
                    } else {
                        dropdown.innerHTML = '<div class="p-3 text-muted small text-center">No matching records found.</div>';
                        dropdown.classList.add('show');
                    }
                })
                .catch(() => {
                    dropdown.classList.remove('show');
                });
        }, 300);
    });

    document.addEventListener('click', (e) => {
        if (!searchInput.contains(e.target) && !dropdown.contains(e.target)) {
            dropdown.classList.remove('show');
        }
    });
}

// Unsaved Draft Local Storage (Offline feature)
function initOfflineDraftStorage() {
    const wizardForm = document.getElementById('new-test-form');
    if (!wizardForm) return;

    // Load saved draft if exists
    const savedDraft = localStorage.getItem('fieldguard_test_draft');
    if (savedDraft) {
        try {
            const data = JSON.parse(savedDraft);
            Object.keys(data).forEach(key => {
                const field = wizardForm.elements[key];
                if (field) field.value = data[key];
            });
            const draftNotice = document.getElementById('draft-restored-notice');
            if (draftNotice) draftNotice.style.display = 'block';
        } catch (e) {
            console.error('Draft parsing error', e);
        }
    }

    // Save draft on change
    wizardForm.addEventListener('change', () => {
        const formData = new FormData(wizardForm);
        const data = {};
        formData.forEach((value, key) => data[key] = value);
        localStorage.setItem('fieldguard_test_draft', JSON.stringify(data));
    });
}

function clearTestDraft() {
    localStorage.removeItem('fieldguard_test_draft');
}

// Generate QR Code Modal
function showSampleQRCode(sampleId, testId) {
    const qrContainer = document.getElementById('qrcode-canvas');
    if (!qrContainer) return;

    qrContainer.innerHTML = '';
    const payload = `FIELDGUARD|SAMPLE:${sampleId}|TEST:${testId}|VERIFIED:PENDING`;

    if (window.QRCode) {
        new QRCode(qrContainer, {
            text: payload,
            width: 180,
            height: 180,
            colorDark : "#0f172a",
            colorLight : "#ffffff",
            correctLevel : QRCode.CorrectLevel.H
        });
    } else {
        qrContainer.innerHTML = `<div class="text-center p-3 font-monospace">${payload}</div>`;
    }

    const sampleTitle = document.getElementById('qr-sample-title');
    if (sampleTitle) sampleTitle.innerText = `Sample QR Code: ${sampleId}`;

    const modalElem = document.getElementById('qrModal');
    if (modalElem && window.bootstrap) {
        const modal = new bootstrap.Modal(modalElem);
        modal.show();
    }
}
