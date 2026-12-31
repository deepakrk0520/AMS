import { createContext, useContext } from 'react'
import { useFetch } from '../hooks/useFetch.js'
import * as cartService from '../services/cartService.js'
import { useAuth } from './AuthContext.jsx'

const CartContext = createContext(null)

/** Shares one cart between the header and the product, cart and checkout pages: useCart(). */
export function CartProvider({ children }) {
  const { user } = useAuth()
  const { data: cart, error, reload, setData: setCart } = useFetch(
    async () => (user ? cartService.getCart() : null), // null: nobody is signed in
    [user?.id],
  )

  // The backend answers every change with the updated cart.
  async function addItem(productId, quantity) {
    setCart(await cartService.addItem(productId, quantity))
  }

  async function setQuantity(productId, quantity) {
    setCart(await cartService.setItemQuantity(productId, quantity))
  }

  async function removeItem(productId) {
    setCart(await cartService.removeItem(productId))
  }

  const value = { cart, error, reload, addItem, setQuantity, removeItem }
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export const useCart = () => useContext(CartContext)
