// Admin menu management
document.getElementById('addItemForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const formData = new FormData(e.target);
    
    try {
        const response = await fetch('/api/menu-items', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        if (data.success) {
            showToast('Menu item added successfully!');
            e.target.reset();
            location.reload();
        }
    } catch (error) {
        console.error('Error:', error);
        showToast('Error adding menu item', 'error');
    }
});

document.querySelectorAll('.delete-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
        if (confirm('Delete this item?')) {
            const id = btn.dataset.id;
            try {
                const response = await fetch(`/api/menu-items/${id}`, { method: 'DELETE' });
                const data = await response.json();
                if (data.success) {
                    location.reload();
                }
            } catch (error) {
                console.error('Error:', error);
                showToast('Error deleting item', 'error');
            }
        }
    });
});

document.querySelectorAll('.edit-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
        const id = btn.dataset.id;
        const card = btn.closest('.menu-item');
        const currentName = card.querySelector('h6').innerText;
        const currentDescription = card.querySelector('p').innerText;
        const currentPrice = card.querySelector('strong').innerText.replace('₹','');

        const name = prompt('Item Name', currentName);
        if (name === null) return;

        const description = prompt('Description', currentDescription);
        if (description === null) return;

        const price = prompt('Price', currentPrice);
        if (price === null) return;

        try {
            const response = await fetch(`/api/menu-items/${id}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    name,
                    description,
                    price
                })
            });

            const data = await response.json();

            if (data.success) {
                showToast('Menu updated successfully');
                setTimeout(() => {
                    location.reload();
                }, 1000);
            } else {
                showToast(data.message, 'danger');
            }
        } catch (error) {
            console.error(error);
            showToast('Update failed', 'danger');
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
