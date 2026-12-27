// Hot Wheels Collection - Frontend JavaScript

const API_BASE = '/api/hotwheels';

document.addEventListener('DOMContentLoaded', () => {
    loadHotWheels();
    setupFormListeners();
});

// === Load & Display ===

async function loadHotWheels() {
    const search = document.getElementById('searchInput').value;
    const treasure = document.getElementById('treasureFilter').value;

    let url = API_BASE + '?';
    if (search) url += `search=${encodeURIComponent(search)}&`;
    if (treasure !== '') url += `treasure_hunt=${treasure}&`;

    try {
        const res = await fetch(url);
        const instance = res.headers.get('X-Instance-Name');
        if (instance) document.getElementById('instanceName').textContent = instance;
        const data = await res.json();
        renderCars(data.items);
        updateStats(data.items);
        document.getElementById('totalCount').textContent = `${data.total} car${data.total !== 1 ? 's' : ''}`;
    } catch (err) {
        console.error('Failed to load Hot Wheels:', err);
        document.getElementById('carsGrid').innerHTML = `
            <div class="col-12 text-center text-muted py-5">
                <i class="bi bi-exclamation-circle display-1"></i>
                <h4 class="mt-3">Could not load collection</h4>
                <p>Make sure the server is running and check the console for details.</p>
            </div>
        `;
    }
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, c => (
        { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
    ));
}

// Color is free text, so only apply it when it is a valid CSS color
function colorBadge(color) {
    let attrs = 'class="badge bg-secondary"';
    if (CSS.supports('color', color)) {
        const ctx = document.createElement('canvas').getContext('2d');
        ctx.fillStyle = color; // normalizes names like "yellow" to #rrggbb
        const text = isLightColor(ctx.fillStyle) ? '#000' : '#fff';
        attrs = `class="badge" style="background-color: ${ctx.fillStyle}; color: ${text};"`;
    }
    return `<span ${attrs}>${escapeHtml(color)}</span>`;
}

function renderCars(items) {
    const grid = document.getElementById('carsGrid');

    if (items.length === 0) {
        grid.innerHTML = `
            <div class="col-12 text-center text-muted py-5">
                <i class="bi bi-car-front" style="font-size: 5rem;"></i>
                <h4 class="mt-3">Your collection is empty</h4>
                <p>Click "Add New" to add your first Hot Wheel!</p>
            </div>
        `;
        return;
    }

    grid.innerHTML = items.map(item => `
        <div class="col-xl-3 col-lg-4 col-md-6">
            <div class="card bg-dark car-card h-100 position-relative">
                ${item.treasure_hunt || item.super_treasure_hunt ? `
                    <div class="treasure-badge">
                        ${item.super_treasure_hunt ? '<span class="badge bg-info me-1"><i class="bi bi-gem"></i> $uper</span>' : ''}
                        ${item.treasure_hunt ? '<span class="badge bg-danger"><i class="bi bi-star-fill"></i> TH</span>' : ''}
                    </div>
                ` : ''}
                <div class="card-actions">
                    <button class="btn btn-sm btn-outline-info me-1" onclick="editCar(${item.id})" title="Edit">
                        <i class="bi bi-pencil"></i>
                    </button>
                    <button class="btn btn-sm btn-outline-danger" data-name="${escapeHtml(item.model_name)}" onclick="confirmDelete(${item.id}, this.dataset.name)" title="Delete">
                        <i class="bi bi-trash"></i>
                    </button>
                </div>
                ${item.image_url
                    ? `<img src="${escapeHtml(item.image_url)}" class="card-img-top" alt="${escapeHtml(item.model_name)}" style="cursor: pointer;" onclick="showImage(this.src)">`
                    : `<div class="card-img-top placeholder-img"><i class="bi bi-car-front-fill"></i></div>`
                }
                <div class="card-body">
                    <h5 class="card-title text-warning mb-1">${escapeHtml(item.model_name)}</h5>
                    ${item.series ? `<p class="card-text text-muted small mb-1">${escapeHtml(item.series)}</p>` : ''}
                    <div class="d-flex justify-content-between align-items-center mt-2">
                        <div>
                            ${item.year ? `<span class="badge bg-secondary me-1">${item.year}</span>` : ''}
                            ${item.color ? colorBadge(item.color) : ''}
                        </div>
                        ${item.current_value != null ? `<span class="text-success fw-bold">$${item.current_value.toFixed(2)}</span>` : ''}
                    </div>
                    ${item.notes ? `<p class="card-text small text-muted mt-2 mb-0"><i class="bi bi-chat-dots"></i> ${escapeHtml(item.notes)}</p>` : ''}
                </div>
            </div>
        </div>
    `).join('');
}

function updateStats(items) {
    document.getElementById('statTotal').textContent = items.length;
    document.getElementById('statTH').textContent = items.filter(i => i.treasure_hunt).length;
    document.getElementById('statSuper').textContent = items.filter(i => i.super_treasure_hunt).length;

    const totalValue = items.reduce((sum, i) => sum + (i.current_value || 0), 0);
    document.getElementById('statValue').textContent = `$${totalValue.toFixed(2)}`;
}

function isLightColor(hex) {
    const color = hex.replace('#', '');
    const r = parseInt(color.substr(0, 2), 16);
    const g = parseInt(color.substr(2, 2), 16);
    const b = parseInt(color.substr(4, 2), 16);
    return (r * 299 + g * 587 + b * 114) / 1000 > 128;
}

// === CRUD Operations ===

// The API rejects "" for numeric fields, so leave blank inputs out of the request
function removeEmptyFields(formData) {
    for (const [key, value] of [...formData]) {
        if (value === '') formData.delete(key);
    }
    return formData;
}

async function createCar(formData) {
    const res = await fetch(API_BASE, {
        method: 'POST',
        body: removeEmptyFields(formData)
    });
    if (!res.ok) throw new Error(`Create failed: ${res.status}`);
    return res.json();
}

async function updateCar(id, formData) {
    const res = await fetch(`${API_BASE}/${id}`, {
        method: 'PUT',
        body: removeEmptyFields(formData)
    });
    if (!res.ok) throw new Error(`Update failed: ${res.status}`);
    return res.json();
}

async function deleteCar(id) {
    const res = await fetch(`${API_BASE}/${id}`, {
        method: 'DELETE'
    });
    if (!res.ok) throw new Error(`Delete failed: ${res.status}`);
    return res.json();
}

async function getCar(id) {
    const res = await fetch(`${API_BASE}/${id}`);
    if (!res.ok) throw new Error(`Get failed: ${res.status}`);
    return res.json();
}

// === Form Handlers ===

function setupFormListeners() {
    document.getElementById('addForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        try {
            await createCar(formData);
            bootstrap.Modal.getInstance(document.getElementById('addModal')).hide();
            e.target.reset();
            loadHotWheels();
        } catch (err) {
            alert('Error adding car: ' + err.message);
        }
    });

    document.getElementById('editForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const id = document.getElementById('editId').value;
        const formData = new FormData(e.target);
        // Remove edit_id from form data
        formData.delete('edit_id');
        try {
            await updateCar(id, formData);
            bootstrap.Modal.getInstance(document.getElementById('editModal')).hide();
            loadHotWheels();
        } catch (err) {
            alert('Error updating car: ' + err.message);
        }
    });

    document.getElementById('confirmDelete').addEventListener('click', async () => {
        const id = document.getElementById('confirmDelete').dataset.carId;
        try {
            await deleteCar(id);
            bootstrap.Modal.getInstance(document.getElementById('deleteModal')).hide();
            loadHotWheels();
        } catch (err) {
            alert('Error deleting car: ' + err.message);
        }
    });
}

async function editCar(id) {
    try {
        const car = await getCar(id);
        document.getElementById('editForm').reset();
        document.getElementById('editId').value = car.id;
        document.getElementById('editModelName').value = car.model_name || '';
        document.getElementById('editSeries').value = car.series || '';
        document.getElementById('editYear').value = car.year || '';
        document.getElementById('editColor').value = car.color || '';
        document.getElementById('editPrice').value = car.purchase_price ?? '';
        document.getElementById('editTH').checked = car.treasure_hunt || false;
        document.getElementById('editSuper').checked = car.super_treasure_hunt || false;
        document.getElementById('editValue').value = car.current_value ?? '';
        document.getElementById('editNotes').value = car.notes || '';

        bootstrap.Modal.getOrCreateInstance(document.getElementById('editModal')).show();
    } catch (err) {
        alert('Error loading car details: ' + err.message);
    }
}

function confirmDelete(id, name) {
    document.getElementById('deleteName').textContent = name;
    document.getElementById('confirmDelete').dataset.carId = id;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('deleteModal')).show();
}

function showImage(url) {
    document.getElementById('fullImage').src = url;
    bootstrap.Modal.getOrCreateInstance(document.getElementById('imageModal')).show();
}
