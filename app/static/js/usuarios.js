

const modalNuevoUsuario = new bootstrap.Modal(document.getElementById('modalNuevoUsuario'));

const modalEditarUsuario = new bootstrap.Modal(document.getElementById('modalEditarUsuario'));

const selectRol = document.getElementById('selectRol');

const editRol = document.getElementById('editRol')



function abrirModalNuevoUsuario() {
    document.getElementById('tituloModal').innerText = 'Nuevo Usuario';
    document.getElementById('nombre').value = '';
    document.getElementById('username').value = '';
    document.getElementById('email').value = '';
    document.getElementById('selectRol').value = '';
    document.getElementById('activo').checked = true;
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
    console.log('Datos del usuario a editar:', btn.dataset);
    document.getElementById('#tituloModal').innerText = 'Editar Perfil';
    document.getElementById('#nombre').value = btn.dataset.nombre;
    document.getElementById('#username').value = btn.dataset.username;
    document.getElementById('#email').value = btn.dataset.email;
    // document.getElementById('editRol').value = btn.dataset.rol;
    document.getElementById('#activo').checked = btn.dataset.activo === 'True';

    // Reiniciamos el select para que no se dupliquen opciones si abrís el modal varias veces
    editRol.innerHTML = '<option value="" disabled selected>-- Seleccioná un rol --</option>';
    
    ROLES_DISPONIBLES.forEach(rol => {
        const option = document.createElement('option');
        option.value = rol; // Envía 'admin', 'cajero' o 'vendedor' al backend
        option.textContent = rol.charAt(0).toUpperCase() + rol.slice(1); // Muestra 'Admin', 'Cajero', 'Vendedor'
        selectRol.appendChild(option);
    });

    modalEditarUsuario.show();
}