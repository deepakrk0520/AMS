import { body, publicApi } from './api.js'

/** `query` is a URL query such as "search=lamp&page=1". Resolves to { content, page }. */
export const searchProducts = (query) => publicApi.get(`/products?${query}`).then(body)

export const getProduct = (id) => publicApi.get(`/products/${id}`).then(body)

/** Resolves to { productId, quantity, inStock }. */
export const getAvailability = (id) => publicApi.get(`/products/${id}/availability`).then(body)

export const listCategories = () => publicApi.get('/categories').then(body)
