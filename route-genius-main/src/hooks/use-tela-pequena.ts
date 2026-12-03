import { useEffect, useState } from "react";

/** Celular (abaixo de 768 px): as telas mostram a versão de consulta. */
export function useTelaPequena(limite = 767) {
  const [pequena, setPequena] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia(`(max-width: ${limite}px)`);
    const mudar = () => setPequena(mq.matches);
    mudar();
    mq.addEventListener("change", mudar);
    return () => mq.removeEventListener("change", mudar);
  }, [limite]);
  return pequena;
}
