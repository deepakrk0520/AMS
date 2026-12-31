# React guide for this project

For readers who are new to React. It explains only what this code uses, with an
example from the project for each idea.

## The idea in one minute

A **component** is a function that returns what should be on the screen. When its
data changes, React calls the function again and updates the page. You never
change the page by hand; you change the data.

```jsx
export default function ProductCard({ product }) {
  return <strong>{product.name}</strong>
}
```

The HTML-like syntax is called JSX. Inside it, `{ }` holds JavaScript.

## Props: data from the parent

The parent writes `<ProductCard product={item} />`, and the component receives
`{ product }`. A child reports back by calling a function it was given, for example
`onSaved` in `AddressForm`.

## State: data a component remembers

```jsx
const [adding, setAdding] = useState(false)
```

`adding` is the current value. Calling `setAdding(true)` changes it and draws the
component again. See `AddressBook.jsx`, which uses it to show or hide a form.

## Showing something only sometimes

```jsx
{adding && <AddressForm />}                              // only if adding is true
if (!product) return <LoadingOrError error={error} />    // stop early while loading
```

## Lists and keys

```jsx
{products.map((product) => <ProductCard key={product.id} product={product} />)}
```

`key` tells React which entry is which. When the key of a component changes, React
throws the old one away and builds a new one. A few forms here use that to become
empty or refilled; a comment says so each time.

## Hooks

Functions that start with `use` are hooks. Call them at the top of a component,
never inside an `if` or a loop. This is why the early `return` always comes after
them.

| Hook | From | Purpose |
|---|---|---|
| `useState` | React | Remember a value |
| `useEffect` | React | Do something after drawing, such as loading data. Used only in `useFetch` and `AuthContext` |
| `useContext` | React | Read shared data, wrapped as `useAuth()` and `useCart()` |
| `useParams`, `useSearchParams`, `useNavigate`, `useLocation` | React Router | Read or change the URL |
| `useFetch`, `useAction` | this project | Load data, and run what the user starts |

### useFetch: load data

```jsx
const { data: product, error } = useFetch(() => getProduct(id), [id])
if (!product) return <LoadingOrError error={error} />
```

It loads when the component appears and again when `id` changes.

### useAction: save something

```jsx
const save = useAction(async (values) => {
  await updateProfile(values)
})

<form onSubmit={save.submit}>
  <Alert>{save.error}</Alert>
  <FormField label="Phone" name="phone" />
  <button disabled={save.pending}>Save</button>
</form>
```

`values` contains every field by its `name`, here `{ phone: '...' }`. The browser
checks rules such as `required` before the form is sent.

## Context: data many components need

`AuthContext` knows the signed-in user and `CartContext` holds the cart. Any
component can ask with `useAuth()` or `useCart()`, without passing the data through
every level.

## Follow one feature through the code

Adding a product to the cart:

1. `App.jsx` maps `/products/:id` to `pages/ProductDetails.jsx`.
2. That page loads the product and shows `components/AddToCart.jsx`.
3. Submitting the form calls `addItem` from `context/CartContext.jsx`.
4. `addItem` calls `services/cartService.js`, which sends `POST /cart/items`.
5. The backend answers with the new cart. `setCart` stores it, and React redraws
   everything that uses the cart, including the number in the header.

## Where things are

| Folder | Contains |
|---|---|
| `pages/` | One component per URL |
| `components/` | Building blocks for the pages |
| `hooks/` | `useFetch` and `useAction` |
| `context/` | Shared data |
| `services/` | All requests to the backend; no React |
| `utils/` | Formatting of money and dates |
| `test/` | Tests |
