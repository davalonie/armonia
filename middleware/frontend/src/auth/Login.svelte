<script>
  import { APP_NAME } from '../lib/brand.js';
  import { createEventDispatcher, onMount } from 'svelte';
  import { call, login, setSession } from '../lib/api.js';
  import { mobileLogin } from '../lib/native.js';

  const dispatch = createEventDispatcher();

  let username = '';
  let password = '';
  let loading = false;
  let error = '';
  let passEl;
  let authentik = false;
  // On the phone the server is typed here, as in the Kotlin app; the browser already knows its own.
  let server = '';
  let defaultsRead = false;
  let setupRequired = false;
  let setupChecked = false;
  let setupError = '';
  let adminCreated = false;
  let navidromeReady = false;
  let confirmPassword = '';
  onMount(async () => {
    if (mobileLogin) {
      const last = await mobileLogin.defaults().catch(() => ({server: '', username: ''}));
      server = last.server;
      if (last.username) username = last.username;
      defaultsRead = true;
      if (server) await refreshSetup(server);
      return;
    }
    call('/api/oidc/config').then(r => authentik = r.enabled).catch(() => {});
  });
  // The Authentik button appears once the typed server offers it.
  let authentikTimer;
  $: if (mobileLogin && defaultsRead) checkAuthentik(server);
  function checkAuthentik(typed) {
    clearTimeout(authentikTimer);
    authentik = false;
    authentikTimer = setTimeout(async () => {
      const r = await mobileLogin.authentik({server: typed}).catch(() => ({enabled: false}));
      if (typed === server) authentik = r.enabled;
    }, 450);
  }

  async function refreshSetup(typed = server) {
    setupChecked = false;
    setupError = '';
    if (!mobileLogin || !typed.trim()) return;
    try {
      const result = await mobileLogin.setupStatus({server: typed});
      if (typed !== server) return;
      setupRequired = !!result.required;
      setupChecked = true;
    } catch (e) {
      if (typed !== server) return;
      setupError = e.message || 'No se pudo consultar la configuración inicial.';
    }
  }

  async function signInWithAuthentik() {
    loading = true;
    if (mobileLogin) {
      error = '';
      try { await mobileLogin.browserSignIn({server}); }
      catch (e) { error = e.message; }
      loading = false;
      return;
    }
    try {
      const {url} = await call('/api/oidc/web', {method: 'POST'});
      location.assign(url);
    } catch (e) {
      error = e.message;
      loading = false;
    }
  }

  async function doLogin() {
    if (!username.trim() || !password) return;
    loading = true;
    error = '';
    if (mobileLogin) {
      if (!setupChecked) {
        await refreshSetup();
        if (!setupChecked) { error = setupError || 'Comprueba primero la conexión con el servidor.'; loading = false; return; }
      }
      if (setupRequired) {
        if (password !== confirmPassword) { error = 'Las contraseñas no coinciden.'; loading = false; return; }
        try {
          const result = await mobileLogin.createAdmin({server, username: username.trim(), password});
          navidromeReady = !!result.navidromeReady;
          adminCreated = true;
        } catch (e) { error = e.message || 'No se pudo crear el administrador.'; }
        loading = false;
        return;
      }
      // The phone keeps the session; it opens the library itself once signed in.
      try { await mobileLogin.signIn({server, username: username.trim(), password}); password = ''; }
      catch (e) { error = e.message || 'No se pudo conectar. Intentalo de nuevo.'; loading = false; }
      return;
    }
    try {
      const result = await login(username.trim(), password);
      setSession(result);
      dispatch('success');
    } catch (e) {
      error = e.status===401 ? 'Usuario o contraseña incorrectos.' : (e.message || 'No se pudo conectar. Intentalo de nuevo.');
      loading = false;
    }
  }

  async function continueAfterSetup() {
    loading = true;
    error = '';
    try { await mobileLogin.signIn({server, username: username.trim(), password}); }
    catch (e) { error = e.message || 'La cuenta se creó. Inicia sesión cuando Navidrome esté disponible.'; loading = false; }
  }
</script>

<div class="fixed inset-0 bg-armonia-bg flex items-center justify-center p-4 z-50">
  <div class="w-full max-w-sm">
    <div class="flex items-center gap-3 justify-center mb-10">
      <span class="grid place-items-center w-10 h-10 rounded-xl border border-purple-200/30 bg-purple-200/10 text-purple-100 text-2xl font-serif">R</span>
      <h1 class="font-london text-3xl text-armonia-text tracking-[.12em]">{APP_NAME}</h1>
    </div>
    <div class="bg-armonia-surface rounded-2xl p-8 border border-white/5 shadow-2xl">
      {#if adminCreated}
        <h2 class="text-xl font-semibold mb-3 text-armonia-text">Administrador creado</h2>
        <p class="text-sm text-armonia-muted mb-5">La cuenta {username} ya está guardada en este servidor.{navidromeReady ? '' : ' Navidrome se conectará al iniciar sesión.'}</p>
      {#if error}<div class="mb-4 p-3 rounded-xl bg-red-500/10 text-red-400 text-sm">{error}</div>{/if}
        <button class="w-full py-3 bg-armonia-accent hover:bg-armonia-accentHover text-armonia-bg font-semibold rounded-xl" disabled={loading} on:click={continueAfterSetup}>
          {loading ? 'Conectando…' : 'Continuar'}
        </button>
      {:else}
      <h2 class="text-xl font-semibold mb-6 text-armonia-text">{mobileLogin && setupRequired ? 'Crear administrador' : 'Iniciar sesion'}</h2>
      {#if error || setupError}
        <div class="mb-4 p-3 rounded-xl bg-red-500/10 text-red-400 text-sm">{error || setupError}</div>
      {/if}
      <form on:submit|preventDefault={doLogin}>
        {#if mobileLogin}
          <label class="block mb-4">
            <span class="block text-sm text-armonia-muted mb-1.5 font-medium">URL del servidor (p. ej. http://192.168.1.50:8000)</span>
            <input
              type="url"
              bind:value={server}
              autocomplete="url"
              autocapitalize="off"
              spellcheck="false"
              placeholder="https://"
              class="w-full bg-armonia-bg text-armonia-text placeholder-armonia-muted rounded-xl py-3 px-4 focus:outline-hidden focus:ring-2 focus:ring-armonia-accent/50 transition-all border border-white/10"
              on:input={() => { setupChecked = false; setupRequired = false; setupError = ''; }}
              on:blur={() => refreshSetup()}
            >
          </label>
          <button type="button" class="-mt-2 mb-4 text-left text-sm text-armonia-accent" disabled={loading || !server.trim()} on:click={() => refreshSetup()}>
            {setupChecked ? 'Actualizar estado del servidor' : 'Comprobar servidor'}
          </button>
        {/if}
        <label class="block mb-4">
          <span class="block text-sm text-armonia-muted mb-1.5 font-medium">Usuario</span>
          <input
            type="text"
            bind:value={username}
            required
            minlength={mobileLogin && setupRequired ? 3 : 1}
            autocomplete="username"
            placeholder="Usuario"
            autofocus
            on:keydown={e => { if (e.key === 'Enter') passEl?.focus(); }}
            class="w-full bg-armonia-bg text-armonia-text placeholder-armonia-muted rounded-xl py-3 px-4 focus:outline-hidden focus:ring-2 focus:ring-armonia-accent/50 transition-all border border-white/10"
          >
        </label>
        <label class="block mb-6">
          <span class="block text-sm text-armonia-muted mb-1.5 font-medium">Contraseña</span>
          <input
            type="password"
            bind:value={password}
            bind:this={passEl}
            required
            autocomplete={mobileLogin && setupRequired ? 'new-password' : 'current-password'}
            minlength={mobileLogin && setupRequired ? 12 : 1}
            class="w-full bg-armonia-bg text-armonia-text placeholder-armonia-muted rounded-xl py-3 px-4 focus:outline-hidden focus:ring-2 focus:ring-armonia-accent/50 transition-all border border-white/10"
          >
        </label>
        {#if mobileLogin && setupRequired}
          <label class="block mb-6">
            <span class="block text-sm text-armonia-muted mb-1.5 font-medium">Repite la contraseña</span>
            <input type="password" bind:value={confirmPassword} autocomplete="new-password" minlength="12" required
              class="w-full bg-armonia-bg text-armonia-text placeholder-armonia-muted rounded-xl py-3 px-4 focus:outline-hidden focus:ring-2 focus:ring-armonia-accent/50 transition-all border border-white/10">
          </label>
        {/if}
        <button
          type="submit"
          disabled={loading || (mobileLogin && !setupChecked)}
          class="w-full py-3 bg-armonia-accent hover:bg-armonia-accentHover text-armonia-bg font-semibold rounded-xl transition-colors disabled:opacity-70"
        >
          {#if loading}
            <i class="ph ph-circle-notch animate-spin-slow mr-2"></i>Entrando…
          {:else}
            {mobileLogin && setupRequired ? 'Crear administrador' : 'Entrar'}
          {/if}
        </button>
      </form>
      {#if authentik && !setupRequired}
        <button class="w-full mt-3 py-3 border border-white/20 rounded-xl" disabled={loading}
          on:click={signInWithAuthentik}>Entrar con Authentik</button>
      {/if}
      {/if}
    </div>
    <p class="text-center text-sm text-armonia-muted mt-6">Inicia sesión con tu cuenta de Requiem</p>
  </div>
</div>
