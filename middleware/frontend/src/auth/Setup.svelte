<script>
  import { createEventDispatcher } from 'svelte';
  import { call } from '../lib/api.js';

  const dispatch = createEventDispatcher();
  let username = '';
  let password = '';
  let confirm = '';
  let busy = false;
  let error = '';
  let created = false;

  async function createAdmin() {
    error = '';
    if (password !== confirm) { error = 'Las contraseñas no coinciden.'; return; }
    busy = true;
    try {
      await call('/api/setup/admin', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      });
      created = true;
    } catch (e) {
      error = e.status === 409
        ? 'La configuración inicial ya se completó. Recarga la página.'
        : (typeof e.detail === 'string' ? e.detail : 'No se pudo crear la cuenta. Revisa los datos e inténtalo de nuevo.');
    } finally { busy = false; }
  }
</script>

<main class="setup-shell">
  <section class="setup-card" aria-labelledby="setup-title">
    <div class="setup-brand"><span class="brand-mark">R</span><span>REQUIEM</span></div>
    {#if created}
      <div class="setup-kicker">Servidor inicializado</div>
      <h1 id="setup-title">Administrador creado</h1>
      <p class="setup-copy">La cuenta <strong>{username}</strong> ya está guardada en este servidor.</p>
      <p class="setup-note">Ya puedes entrar en Requiem con la cuenta de administrador. Desde allí podrás crear cuentas personales para los demás usuarios.</p>
      <button class="setup-submit" on:click={() => dispatch('complete')}>Continuar</button>
    {:else}
      <div class="setup-kicker">Primera ejecución</div>
      <h1 id="setup-title">Crea tu administrador</h1>
      <p class="setup-copy">Esta cuenta administrará Requiem. El formulario solo aparece mientras no haya ninguna cuenta guardada.</p>
      {#if error}<div class="setup-error" role="alert">{error}</div>{/if}
      <form on:submit|preventDefault={createAdmin}>
        <label>
          <span>Nombre de usuario</span>
          <input bind:value={username} required minlength="3" maxlength="32" autocomplete="username" autocapitalize="none" spellcheck="false" placeholder="admin">
          <small>3–32 caracteres: letras, números, punto, guion o guion bajo.</small>
        </label>
        <label>
          <span>Contraseña</span>
          <input bind:value={password} required minlength="12" maxlength="1024" type="password" autocomplete="new-password" placeholder="Al menos 12 caracteres">
        </label>
        <label>
          <span>Repite la contraseña</span>
          <input bind:value={confirm} required minlength="12" maxlength="1024" type="password" autocomplete="new-password">
        </label>
        <button class="setup-submit" type="submit" disabled={busy}>
          {busy ? 'Creando cuenta…' : 'Crear administrador'}
        </button>
      </form>
    {/if}
    <div class="setup-foot"><span class="status-dot"></span>Configuración guardada en este servidor</div>
  </section>
</main>

<style>
  .setup-shell{min-height:100dvh;display:grid;place-items:center;padding:24px;background:radial-gradient(ellipse at 50% 0%,#29202f 0%,#121015 56%);color:#f4eff7;font-family:Inter,system-ui,sans-serif}
  .setup-card{width:min(100%,460px);padding:clamp(28px,6vw,48px);border:1px solid #ffffff16;border-radius:24px;background:#1a1720eF;box-shadow:0 28px 90px #0008;backdrop-filter:blur(16px)}
  .setup-brand{display:flex;align-items:center;gap:12px;margin-bottom:48px;color:#e8d8ff;font-size:13px;font-weight:750;letter-spacing:.22em}
  .brand-mark{display:grid;width:36px;height:36px;place-items:center;border:1px solid #d5b8ff70;border-radius:11px;background:linear-gradient(145deg,#c59cff32,#ffffff08);font-family:Georgia,serif;font-size:23px;letter-spacing:0}
  .setup-kicker{color:#c6a5ec;font-size:12px;font-weight:700;letter-spacing:.13em;text-transform:uppercase}
  h1{margin:8px 0 12px;font-size:clamp(28px,6vw,36px);line-height:1.13;letter-spacing:-.035em}
  .setup-copy,.setup-note{color:#bdb5c4;font-size:14px;line-height:1.65}
  .setup-note{margin:18px 0;padding:13px 15px;border-left:2px solid #b990e8;background:#ffffff06}
  form{display:grid;gap:20px;margin-top:30px}
  label{display:grid;gap:8px;font-size:13px;font-weight:600}
  input{width:100%;height:48px;padding:0 14px;border:1px solid #ffffff22;border-radius:11px;background:#100e14;color:#fff;font:inherit;outline:none}
  input:focus{border-color:#c49bea;box-shadow:0 0 0 3px #c49bea22}
  input::placeholder{color:#77717f}
  small{color:#928a99;font-size:11px;font-weight:400;line-height:1.5}
  .setup-submit{width:100%;min-height:48px;margin-top:6px;border:0;border-radius:11px;background:#c9a8ee;color:#20162a;font:inherit;font-weight:750;transition:background .15s,transform .15s}
  .setup-submit:hover{background:#dbc3f6;transform:translateY(-1px)}
  .setup-submit:disabled{opacity:.6;transform:none}
  .setup-error{margin-top:22px;padding:12px 14px;border:1px solid #f8717140;border-radius:10px;background:#ef444415;color:#fecaca;font-size:13px}
  .setup-foot{display:flex;align-items:center;gap:9px;margin-top:30px;padding-top:20px;border-top:1px solid #ffffff12;color:#8f8796;font-size:11px}
  .status-dot{width:7px;height:7px;border-radius:50%;background:#79d5aa;box-shadow:0 0 10px #79d5aa80}
  @media(prefers-reduced-motion:reduce){.setup-submit{transition:none}}
</style>
