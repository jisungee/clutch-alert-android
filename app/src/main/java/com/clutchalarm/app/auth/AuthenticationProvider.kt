package com.clutchalarm.app.auth

/** Every build uses server authentication when an API origin is configured. */
object AuthenticationProvider {
    fun create(sessionStore: SessionStore = InMemorySessionStore()): AuthenticationRepository = if (com.clutchalarm.app.BuildConfig.API_BASE_URL.isBlank()) UnavailableAuthenticationRepository(sessionStore)
        else HttpAuthenticationRepository(sessionStore, com.clutchalarm.app.network.HttpApi(com.clutchalarm.app.BuildConfig.API_BASE_URL))
}
