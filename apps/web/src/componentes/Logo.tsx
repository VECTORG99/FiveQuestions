import estilos from "./Logo.module.css";

/**
 * Marca de ViajaTú (#97): el pin con montañas y río, y la palabra «ViajaTú» en Poppins. El dibujo es decorativo; el
 * nombre lo da el texto, así que los lectores de pantalla leen «ViajaTú».
 */
export function Logo() {
  return (
    <p className={estilos.logo}>
      <PinViajaTu className={estilos.pin} />
      <span>
        Viaja<span className={estilos.tu}>Tú</span>
      </span>
    </p>
  );
}

/** El pin solo, con los colores de los tokens. El favicon (app/icon.svg) es el mismo dibujo sobre fondo río. */
export function PinViajaTu({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 32 40" aria-hidden="true" focusable="false">
      <path
        d="M16 2.5C8.8 2.5 3 8.1 3 15c0 9.3 13 22.5 13 22.5S29 24.3 29 15C29 8.1 23.2 2.5 16 2.5Z"
        fill="var(--color-superficie)"
        stroke="var(--color-rio)"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <path d="M8.5 21 13.5 12.5l3.2 4.6 2.6-3.1 4.2 7Z" fill="var(--color-rio)" />
      <path d="m13.5 12.5 1.9 2.8-1.9-.7-1.8.8Z" fill="var(--color-coral)" />
      <path
        d="M10 24.5c2-1.4 4-1.4 6 0s4 1.4 6 0"
        fill="none"
        stroke="var(--color-rio)"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
    </svg>
  );
}
