<script>
  import { onMount } from 'svelte';
  import { call } from '../lib/api.js';

  let users=[];
  let username='',password='';
  let loading=true,saving=false,error='',message='';

  async function refresh(){
    loading=true;error='';
    try{users=(await call('/api/admin/users')).users||[];}
    catch(e){error=typeof e.detail==='string'?e.detail:'No se pudo cargar la lista de cuentas.';}
    finally{loading=false;}
  }
  async function create(){
    saving=true;error='';message='';
    try{
      await call('/api/admin/users',{method:'POST',body:JSON.stringify({username,password})});
      username='';password='';message='Cuenta creada. El usuario ya puede iniciar sesión.';
      await refresh();
    }catch(e){error=typeof e.detail==='string'?e.detail:'No se pudo crear la cuenta. Comprueba el usuario y la contraseña.';}
    finally{saving=false;}
  }
  async function toggle(user){
    error='';message='';
    try{await call(`/api/admin/users/${encodeURIComponent(user.id)}`,{method:'PATCH',body:JSON.stringify({active:!user.is_active})});await refresh();}
    catch(e){error=typeof e.detail==='string'?e.detail:'No se pudo actualizar la cuenta.';}
  }
  onMount(()=>void refresh());
</script>

<section class="account-manager" aria-labelledby="accounts-heading">
  <div class="section-title"><div><h3 id="accounts-heading">Cuentas de Requiem</h3><p>Cada cuenta tiene su biblioteca, historial y estadísticas personales.</p></div><button class="refresh" on:click={refresh} aria-label="Actualizar cuentas"><i class="ph ph-arrows-clockwise"></i></button></div>
  {#if error}<p class="error" role="alert">{error}</p>{/if}
  {#if message}<p class="success" role="status">{message}</p>{/if}
  {#if loading}<p class="muted">Cargando cuentas…</p>
  {:else}
    <div class="account-list">
      {#each users as user}
        <div class="account-row">
          <span class="avatar">{user.username.slice(0,1).toUpperCase()}</span>
          <span class="identity"><b>{user.username}</b><small>{user.is_admin?'Administrador':'Usuario'} · {user.is_active?'Activa':'Desactivada'}</small></span>
          {#if !user.is_admin || users.filter(u=>u.is_admin&&u.is_active).length>1}
            <button class:enabled={user.is_active} class="state" on:click={()=>toggle(user)}>{user.is_active?'Desactivar':'Activar'}</button>
          {/if}
        </div>
      {/each}
    </div>
    <form on:submit|preventDefault={create}>
      <h4>Añadir usuario</h4>
      <label>Usuario<input bind:value={username} required minlength="3" maxlength="32" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="nombre"></label>
      <label>Contraseña inicial<input bind:value={password} required minlength="12" maxlength="1024" type="password" autocomplete="new-password" placeholder="Al menos 12 caracteres"></label>
      <button class="create" disabled={saving}>{saving?'Creando…':'Crear cuenta'}</button>
    </form>
  {/if}
</section>

<style>
  .account-manager{display:grid;gap:16px;padding-top:4px}
  .section-title{display:flex;align-items:center;justify-content:space-between;gap:12px}
  h3{margin:0;color:#fff;font-size:1rem;font-weight:700}
  .section-title p,.muted{margin:4px 0 0;color:#aaa2b2;font-size:.82rem;line-height:1.45}
  .refresh{width:36px;height:36px;display:grid;place-items:center;border:1px solid #ffffff20;border-radius:10px;color:#ddd}
  .account-list{display:grid;gap:8px}
  .account-row{display:flex;align-items:center;gap:10px;padding:10px;border:1px solid #ffffff12;border-radius:12px;background:#ffffff05}
  .avatar{width:34px;height:34px;display:grid;place-items:center;border-radius:10px;background:#c9a8ee22;color:#e3cefa;font-weight:700}
  .identity{flex:1;min-width:0;display:grid;gap:3px}.identity b{overflow:hidden;text-overflow:ellipsis}.identity small{color:#aaa2b2;font-size:.75rem}
  .state{padding:7px 10px;border-radius:8px;border:1px solid #ffffff20;color:#d4cbdc;font-size:.78rem}.state.enabled{color:#ffb4a8;border-color:#ff8a8048}
  form{display:grid;gap:11px;padding-top:14px;border-top:1px solid #ffffff14}
  h4{margin:0;color:#fff;font-size:.9rem}
  label{display:grid;gap:6px;color:#aaa2b2;font-size:.8rem}
  input{height:42px;padding:0 12px;border:1px solid #ffffff20;border-radius:9px;background:#100e14;color:#fff;outline:none}
  input:focus{border-color:#c49bea}
  .create{height:42px;border-radius:10px;background:#c9a8ee;color:#20162a;font-weight:700}.create:disabled{opacity:.6}
  .error,.success{margin:0;font-size:.83rem}.error{color:#ffb4a8}.success{color:#9be7c4}
</style>
