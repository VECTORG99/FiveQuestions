import ui from "./ui.module.css";

export function Cargando({ texto }: { texto: string }) {
  return (
    <p role="status" className={ui.estado}>
      {texto}
    </p>
  );
}

/** El identificador de la solicitud que falló, para que soporte la encuentre en los logs (#38, ERR-02). */
export function CodigoDeSoporte({ codigo }: { codigo: string | null | undefined }) {
  if (!codigo) return null;
  return (
    <p className={ui.soporte}>
      Si el problema sigue, comparte este código con soporte: <code>{codigo}</code>
    </p>
  );
}

export function AvisoDeError({
  mensaje,
  codigoDeSoporte,
  onReintentar,
}: {
  mensaje: string;
  codigoDeSoporte?: string | null;
  onReintentar?: () => void;
}) {
  return (
    <div role="alert" className={ui.estado}>
      <p>{mensaje}</p>
      <CodigoDeSoporte codigo={codigoDeSoporte} />
      {onReintentar ? (
        <button type="button" className={ui.botonPrincipal} onClick={onReintentar}>
          Reintentar
        </button>
      ) : null}
    </div>
  );
}
