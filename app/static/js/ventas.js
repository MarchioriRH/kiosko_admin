// ID de la caja abierta inyectado desde Flask
const TERMINAL = DATOS_CAJA.numero_terminal;
const CAJA_ID = DATOS_CAJA.id;
let carrito = [];
let timeoutBusqueda = null;

const inputBusqueda = document.getElementById('input-busqueda');
const listaResultados = document.getElementById('lista-resultados');

// Escuchar escritura y Enter (lector de código de barras)
if (inputBusqueda) {
    inputBusqueda.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            clearTimeout(timeoutBusqueda);
            buscarProductos(this.value.trim(), true);
        }
    });

    inputBusqueda.addEventListener('input', function() {
        clearTimeout(timeoutBusqueda);
        const q = this.value.trim();
        if (q.length < 2) {
            listaResultados.style.display = 'none';
            return;
        }
        // Espera 200ms después de tipear para no saturar el servidor
        timeoutBusqueda = setTimeout(() => buscarProductos(q, false), 200);
    });
}

// Atajos de teclado rápidos para el cajero
document.addEventListener('keydown', function(e) {
    if (e.key === 'F2') {
        e.preventDefault();
        inputBusqueda?.focus();
    } else if (e.key === 'F9') {
        e.preventDefault();
        confirmarVenta();
    }
});

async function buscarProductos(termino, esEnter) {
    if (!termino) return;
    const resp = await fetch(`/pos/buscar-producto?q=${encodeURIComponent(termino)}`);
    const productos = await resp.json();

    // Si presionó Enter (escáner) y hay 1 resultado exacto, lo agrega directo
    if (esEnter && productos.length === 1) {
        agregarAlCarrito(productos[0]);
        inputBusqueda.value = '';
        listaResultados.style.display = 'none';
        return;
    }

    mostrarResultados(productos);
}

function mostrarResultados(productos) {
    listaResultados.innerHTML = '';
    if (productos.length === 0) {
        listaResultados.style.display = 'none';
        return;
    }

    productos.forEach(p => {
        const item = document.createElement('button');
        item.type = 'button';
        item.className = 'list-group-item list-group-item-action d-flex justify-content-between align-items-center';
        item.innerHTML = `
            <div>
                <strong>${p.nombre}</strong>
                <small class="text-muted d-block">Cód: ${p.codigo || 'S/C'} | Stock: ${p.stock}</small>
            </div>
            <span class="badge bg-primary fs-6">$ ${parseFloat(p.precio).toFixed(2)}</span>
        `;
        item.onclick = () => {
            agregarAlCarrito(p);
            inputBusqueda.value = '';
            listaResultados.style.display = 'none';
            inputBusqueda.focus();
        };
        listaResultados.appendChild(item);
    });

    listaResultados.style.display = 'block';
}

function agregarAlCarrito(producto) {
    const existente = carrito.find(item => item.producto_id === producto.id);
    if (existente) {
        existente.cantidad += 1;
    } else {
        carrito.push({
            producto_id: producto.id,
            nombre: producto.nombre,
            precio: parseFloat(producto.precio),
            cantidad: 1
        });
    }
    renderizarCarrito();
}

function cambiarCantidad(index, nuevaCantidad) {
    const cant = parseFloat(nuevaCantidad);
    if (isNaN(cant) || cant <= 0) {
        eliminarItem(index);
        return;
    }
    carrito[index].cantidad = cant;
    renderizarCarrito();
}

function eliminarItem(index) {
    carrito.splice(index, 1);
    renderizarCarrito();
    inputBusqueda.focus();
}

function vaciarCarrito() {
    carrito = [];
    document.getElementById('input-paga-con').value = '';
    renderizarCarrito();
    inputBusqueda.focus();
}
function renderizarCarrito() {
    const tbody = document.getElementById('tbody-carrito');
    tbody.innerHTML = '';

    if (carrito.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="text-center text-muted py-4">
                    El carrito está vacío. Escanea un producto para comenzar.
                </td>
            </tr>
        `;
        actualizarTotales(0);
        return;
    }

    let total = 0;
    carrito.forEach((item, index) => {
        const subtotal = item.precio * item.cantidad;
        total += subtotal;

        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${item.nombre}</td>
            <td>$ ${item.precio.toFixed(2)}</td>
            <td>
                <input type="number" class="form-control form-control-sm" min="0.01" step="0.01"
                        value="${item.cantidad}" onchange="cambiarCantidad(${index}, this.value)">
            </td>
            <td>$ ${subtotal.toFixed(2)}</td>
            <td>
                <button type="button" class="btn btn-outline-danger btn-sm" onclick="eliminarItem(${index})">X</button>
            </td>
        `;
        tbody.appendChild(tr);
    });

    actualizarTotales(total);
}

function actualizarTotales(total) {
    document.getElementById('texto-total').innerText = `$ ${total.toFixed(2)}`;
    calcularVuelto();
}

function toggleEfectivo() {
    const metodo = document.getElementById('select-pago').value;
    document.getElementById('bloque-efectivo').style.display = (metodo === 'efectivo') ? 'block' : 'none';
}

function calcularVuelto() {
    const total = carrito.reduce((acc, item) => acc + (item.precio * item.cantidad), 0);
    const pagaCon = parseFloat(document.getElementById('input-paga-con').value) || 0;
    const vuelto = Math.max(0, pagaCon - total);
    document.getElementById('texto-vuelto').innerText = `$ ${vuelto.toFixed(2)}`;
}

async function confirmarVenta() {
    if (carrito.length === 0) {
        alert('Agrega al menos un producto antes de cobrar.');
        inputBusqueda.focus();
        return;
    }

    const btn = document.getElementById('btn-cobrar');
    btn.disabled = true;
    btn.innerText = 'Procesando...';

    const payload = {
        caja_id: CAJA_ID,
        terminal: TERMINAL,
        metodo_pago: document.getElementById('select-pago').value,
        items: carrito.map(item => ({
            producto_id: item.producto_id,
            cantidad: item.cantidad.toString()
        }))
    };

    try {
        const resp = await fetch('/pos/procesar-venta', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await resp.json();

        if (data.ok) {
            alert(`✅ Venta #${data.venta_id} registrada por $ ${data.total}`);
            window.open(
                `/pos/ventas/${data.venta_id}/ticket`,
                'ticketCompra',
                'width=360,height=640'
            );
            vaciarCarrito();
        } else {
            alert(`⚠️ Error: ${data.error}`);
        }
    } catch (err) {
        alert('Error de conexión con el servidor local.');
    } finally {
        btn.disabled = false;
        btn.innerText = '✅ COBRAR VENTA (F9)';
        inputBusqueda.focus();
    }
}