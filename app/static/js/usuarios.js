

const modalNuevoUsuario = new bootstrap.Modal(document.getElementById('modalNuevoUsuario'));

const modalEditarUsuario = new bootstrap.Modal(document.getElementById('modalEditarUsuario'));

const selectRol = document.getElementById('selectRol');

const editRol = document.getElementById('editRol')

const formEditar = document.getElementById('formEditarUsuario');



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
    document.getElementById('userId').innerText = btn.dataset.user_id;
    document.getElementById('#nombre').value = btn.dataset.nombre;
    document.getElementById('#username').value = btn.dataset.username;
    document.getElementById('#email').value = btn.dataset.email;
    document.getElementById('#activo').checked = btn.dataset.activo === 'True';

    // Reiniciamos el select para que no se dupliquen opciones si abrís el modal varias veces
    editRol.innerHTML = '<option value="" disabled selected>-- Seleccioná un rol --</option>';
    ROLES_DISPONIBLES.forEach(rol => {
        const option = document.createElement('option');
        option.value = rol; // Envía 'admin', 'cajero' o 'vendedor' al backend
        option.textContent = rol.charAt(0).toUpperCase() + rol.slice(1); // Muestra 'Admin', 'Cajero', 'Vendedor'
        
        if (rol.toLowerCase() === btn.dataset.rol.toLowerCase()) {
            option.selected = true;
        }
        editRol.appendChild(option);          
    });

    formEditar.action = formEditar.dataset.actionBase.replace(/0$/, btn.dataset.user_id);

    modalEditarUsuario.show();
}