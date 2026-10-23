import ui from "./ui.module.css";

export function Cargando({ texto }: { texto: string }) {
  return (
    <p role="status" className={ui.estado}>
      {texto}
    </p>
  );
}

export function AvisoDeError({ mensaje, onReintentar }: { mensaje: string; onReintentar?: () => void }) {
  return (
    <div role="alert" className={ui.estado}>
      <p>{mensaje}</p>
      {onReintentar ? (
        <button type="button" className={ui.botonPrincipal} onClick={onReintentar}>
          Reintentar
        </button>
      ) : null}
    </div>
  );
}
