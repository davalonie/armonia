package com.armonia.app.web

import androidx.lifecycle.lifecycleScope
import com.armonia.app.data.api.SetupAdminRequest
import com.armonia.app.security.BrowserLogin
import com.armonia.app.security.PasswordLogin
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.CapacitorPlugin
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch

/** Native server discovery, first-admin setup, and sign-in for the isolated login activity. */
@CapacitorPlugin(name = "ArmoniaLogin")
class LoginPlugin : Plugin() {
    private val screen get() = activity as LoginActivity

    @PluginMethod fun defaults(call: PluginCall) {
        screen.lifecycleScope.launch {
            call.resolve(JSObject().put("server", screen.prefs.serverUrl.first().orEmpty())
                .put("username", screen.prefs.lastUsername.first().orEmpty()))
        }
    }

    @PluginMethod fun authentik(call: PluginCall) {
        screen.lifecycleScope.launch {
            call.resolve(JSObject().put("enabled", BrowserLogin.available(call.getString("server").orEmpty())))
        }
    }

    @PluginMethod fun setupStatus(call: PluginCall) {
        screen.lifecycleScope.launch {
            val server = BrowserLogin.origin(call.getString("server").orEmpty())
            if (server == null) {
                call.reject("Introduce el origen del servidor con HTTPS (HTTP disponible en debug)")
                return@launch
            }
            try {
                screen.prefs.saveServerUrl(server)
                val response = screen.api.setupStatus()
                if (!response.isSuccessful) {
                    call.reject("No se pudo consultar la configuración inicial (HTTP ${response.code()})")
                    return@launch
                }
                call.resolve(JSObject().put("required", response.body()?.required ?: false))
            } catch (_: Exception) {
                call.reject("No se pudo conectar con el servidor")
            }
        }
    }

    @PluginMethod fun createAdmin(call: PluginCall) {
        screen.lifecycleScope.launch {
            val server = BrowserLogin.origin(call.getString("server").orEmpty())
            if (server == null) {
                call.reject("Introduce el origen del servidor con HTTPS (HTTP disponible en debug)")
                return@launch
            }
            try {
                screen.prefs.saveServerUrl(server)
                val response = screen.api.setupAdmin(SetupAdminRequest(
                    call.getString("username").orEmpty().trim(), call.getString("password").orEmpty()))
                val result = response.body()
                if (!response.isSuccessful || result?.ok != true) {
                    call.reject("No se pudo crear el administrador (HTTP ${response.code()})")
                    return@launch
                }
                call.resolve(JSObject().put("username", result.username).put("navidromeReady", result.navidromeReady))
            } catch (_: Exception) {
                call.reject("No se pudo conectar con el servidor")
            }
        }
    }

    @PluginMethod fun signIn(call: PluginCall) {
        screen.lifecycleScope.launch {
            val error = PasswordLogin.signIn(screen.api, screen.prefs, call.getString("server").orEmpty(),
                call.getString("username").orEmpty(), call.getString("password").orEmpty())
            if (error != null) call.reject(error)
            else { call.resolve(); screen.openLibrary() }
        }
    }

    @PluginMethod fun browserSignIn(call: PluginCall) {
        screen.lifecycleScope.launch {
            try {
                BrowserLogin.start(screen, call.getString("server").orEmpty(), screen.prefs)
                call.resolve()
            } catch (_: Exception) { call.reject("No se ha podido abrir el navegador") }
        }
    }
}
