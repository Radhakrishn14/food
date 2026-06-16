// Table management
document.getElementById('addTableForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const tableNumber = document.getElementById('tableNumber').value;
    
    try {
        const response = await fetch('/api/tables', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ table_number: tableNumber })
        });
        
        const data = await response.json();
        if (data.success) {
            showToast('Table created successfully!');
            document.getElementById('tableNumber').value = '';
            location.reload();
        }
    } catch (error) {
        console.error('Error:', error);
        showToast('Error creating table', 'error');
    }
});

document.querySelectorAll('.qr-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
        const tableNumber = btn.dataset.number;
        try {
            const response = await fetch(`/api/tables/${tableNumber}/qr`);
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            
            document.getElementById('qrImage').src = url;
            document.getElementById('downloadBtn').href = url;
            document.getElementById('downloadBtn').download = `table_${tableNumber}_qr.png`;
            
            new bootstrap.Modal(document.getElementById('qrModal')).show();
        } catch (error) {
            console.error('Error:', error);
            showToast('Error generating QR code', 'error');
        }
    });
});

document.querySelectorAll('.delete-table-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
        if (confirm('Delete this table?')) {
            const id = btn.dataset.id;
            try {
                const response = await fetch(`/api/tables/${id}`, { method: 'DELETE' });
                const data = await response.json();
                if (data.success) {
                    location.reload();
                }
            } catch (error) {
                console.error('Error:', error);
                showToast('Error deleting table', 'error');
            }
        }
    });
});

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} alert-dismissible fade show`;
    toast.style.position = 'fixed';
    toast.style.bottom = '20px';
    toast.style.right = '20px';
    toast.style.maxWidth = '300px';
    toast.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 3000);
}
