/** An error message, or nothing when there is none. */
export default function Alert({ children }) {
  return children && <p className="alert alert-error" role="alert">{children}</p>
}
