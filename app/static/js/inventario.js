

const modalProd = new bootstrap.Modal(document.getElementById('modalProducto'));

function abrirModalNuevo() {
    document.getElementById('tituloModal').innerText = 'Nuevo Producto';
    document.getElementById('prod-id').value = '';
    document.getElementById('prod-codigo').value = '';
    document.getElementById('prod-nombre').value = '';
    document.getElementById('prod-categoria').value = 'General';
    document.getElementById('prod-costo').value = '0.00';
    document.getElementById('prod-venta').value = '';
    document.getElementById('prod-stock').value = '0';
    document.getElementById('prod-minimo').value = '5';
    modalProd.show();
}

function abrirModalEditar(btn) {
    document.getElementById('tituloModal').innerText = 'Editar Producto';
    document.getElementById('prod-id').value = btn.dataset.id;
    document.getElementById('prod-codigo').value = btn.dataset.codigo;
    document.getElementById('prod-nombre').value = btn.dataset.nombre;
    document.getElementById('prod-categoria').value = btn.dataset.categoria;
    document.getElementById('prod-costo').value = btn.dataset.costo;
    document.getElementById('prod-venta').value = btn.dataset.venta;
    document.getElementById('prod-stock').value = btn.dataset.stock;
    document.getElementById('prod-minimo').value = btn.dataset.minimo;
    modalProd.show();
}