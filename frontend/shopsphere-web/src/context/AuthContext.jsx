import { createContext, useContext, useEffect, useState } from 'react'
import { setSessionExpiredHandler } from '../services/api.js'
import * as authService from '../services/authService.js'
import { clearToken, getToken, saveToken } from '../services/tokenStorage.js'

const AuthContext = createContext(null)

/** Knows who is signed in. Every component below it can ask with useAuth(). */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // After a page refresh there may be a token but no user yet, until refreshUser() has finished.
  const [loading, setLoading] = useState(getToken() !== null)

  async function login(credentials) {
    const result = await authService.login(credentials)
    saveToken(result.accessToken)
    setUser(result.user)
  }

  /** Also ends the session on the server. Even if that fails, the user is signed out here. */
  function logout() {
    authService.logout().catch(() => {})
    forgetUser()
  }

  function forgetUser() {
    clearToken()
    setUser(null)
  }

  async function refreshUser() {
    setUser(await authService.fetchCurrentUser())
  }

  // The empty list means: run once, when the app starts.
  useEffect(() => {
    setSessionExpiredHandler(forgetUser)
    if (getToken()) {
      refreshUser().catch(forgetUser).finally(() => setLoading(false))
    }
  }, [])

  const value = {
    user,
    loading,
    isAuthenticated: user !== null,
    isAdmin: user?.role === 'ADMIN',
    login,
    logout,
    refreshUser,
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
