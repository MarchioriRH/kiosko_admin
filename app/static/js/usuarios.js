

const modalNuevoUsuario = new bootstrap.Modal(document.getElementById('modalNuevoUsuario'));
const selectRol = document.getElementById('selectRol');



function abrirModalNuevoUsuario() {
    document.getElementById('tituloModal').innerText = 'Nuevo Usuario';
    document.getElementById('usr-nombre').value = '';
    document.getElementById('usr-username').value = '';
    document.getElementById('usr-email').value = '';
    document.getElementById('usr-rol').value = 'vendedor';
    document.getElementById('usr-activo').checked = true;
    // Reiniciamos el select para que no se dupliquen opciones si abrís el modal varias veces
    selectRol.innerHTML = '<option value="" disabled selected>-- Seleccioná un rol --</option>';
    
    ROLES_DISPONIBLES.forEach(rol => {
      const option = document.createElement('option');
      option.value = rol; // Envía 'admin', 'cajero' o 'vendedor' al backend
      option.textContent = rol.charAt(0).toUpperCase() + rol.slice(1); // Muestra 'Admin', 'Cajero', 'Vendedor'
      selectRol.appendChild(option);
    });
    modalNuevoUsuario.show();
}

function abrirModalEditarUsuario(btn) {
    document.getElementById('tituloModal').innerText = 'Editar Usuario';
    document.getElementById('usr-id').value = btn.dataset.id;
    document.getElementById('usr-nombre').value = btn.dataset.nombre;
    document.getElementById('usr-username').value = btn.dataset.username;
    document.getElementById('usr-email').value = btn.dataset.email;
    document.getElementById('usr-rol').value = btn.dataset.rol;
    document.getElementById('usr-activo').checked = btn.dataset.activo === 'True';
    modalNuevoUsuario.show();
}