/*
 * The backend returns the JWT in the response body, not as a cookie, so it is kept in
 * sessionStorage: it survives a refresh and is gone when the tab closes. Any script on the page
 * can read it, so keep the app free of dangerouslySetInnerHTML and untrusted scripts.
 */
const KEY = 'shopsphere.token'

export const getToken = () => sessionStorage.getItem(KEY)

export const saveToken = (token) => sessionStorage.setItem(KEY, token)

export const clearToken = () => sessionStorage.removeItem(KEY)
