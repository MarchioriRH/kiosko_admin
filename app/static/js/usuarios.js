

const modalNuevoUsuario = new bootstrap.Modal(document.getElementById('modalNuevoUsuario'));

const modalEditarUsuario = new bootstrap.Modal(document.getElementById('modalEditarUsuario'));

const selectRol = document.getElementById('selectRol');

const editRol = document.getElementById('editRol')

const formEditar = document.getElementById('formEditarUsuario');

const alertaErrorEditar = document.getElementById('errorModalEditar');

const formNuevoUsuario = document.getElementById('formNuevoUsuario');

const alertaErrorNuevoUsuario = document.getElementById('errorModalNuevoUsuario');


function abrirModalNuevoUsuario() {
    document.getElementById('nombre').value = '';
    document.getElementById('username').value = '';
    document.getElementById('email').value = '';
    document.getElementById('selectRol').value = '';
    document.getElementById('activo').value = true;

    alertaErrorEditar.classList.add('d-none'); 
    alertaErrorEditar.textContent = '';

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
    const valorActivo = (btn.dataset.activo || '').trim().toLowerCase();
    document.getElementById('editActivo').checked = ['true', '1', 'si', 'sí'].includes(valorActivo);

    document.getElementById('userId').innerText = btn.dataset.user_id;
    document.getElementById('editNombre').value = btn.dataset.nombre;
    document.getElementById('editUsername').value = btn.dataset.username;
    document.getElementById('editEmail').value = btn.dataset.email;

    alertaErrorEditar.classList.add('d-none'); 
    alertaErrorEditar.textContent = '';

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

formEditar.addEventListener('submit', async (event) => {
    event.preventDefault(); // Evita que el navegador recargue la página

    alertaErrorEditar.classList.add('d-none');
    alertaErrorEditar.textContent = '';
    
    try {
        const respuesta = await fetch(formEditar.action, {
            method: 'POST',
            body: new FormData(formEditar)
        });
        
        const datos = await respuesta.json();
        
        if (!respuesta.ok || !datos.ok) {
            alertaErrorEditar.textContent = datos.error || 'No se pudo actualizar el usuario.';
            alertaErrorEditar.classList.remove('d-none');
            return;
        }
        
        // Si guardó bien, recargás para ver la tabla actualizada
        window.location.reload();
    } catch (err) {
        alertaErrorEditar.textContent = 'Error de conexión al intentar guardar.';
        alertaErrorEditar.classList.remove('d-none');
    }
});


formNuevoUsuario.addEventListener('submit', async (event) => {
    event.preventDefault(); // Evita que el navegador recargue la página

    alertaErrorNuevoUsuario.classList.add('d-none');
    alertaErrorNuevoUsuario.textContent = '';
    
    try {
        const respuesta = await fetch(formNuevoUsuario.action, {
            method: 'POST',
            body: new FormData(formNuevoUsuario)
        });
        
        const datos = await respuesta.json();
        
        if (!respuesta.ok || !datos.ok) {
            alertaErrorNuevoUsuario.textContent = datos.error || 'No se pudo guardar el nuevo el usuario.';
            alertaErrorNuevoUsuario.classList.remove('d-none');
            return;
        }
        
        // Si guardó bien, recargás para ver la tabla actualizada
        window.location.reload();
    } catch (err) {
        alertaErrorNuevoUsuario.textContent = 'Error de conexión al intentar guardar.';
        alertaErrorNuevoUsuario.classList.remove('d-none');
    }
});
