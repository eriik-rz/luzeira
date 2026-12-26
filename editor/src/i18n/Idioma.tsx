// El idioma en React: cambiarlo vuelve a pintar toda la interfaz con los textos nuevos.
// Quien manda es Luzeira (`/api/info` trae `language`); en la demo, la API simulada.

import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { currentLanguage, setLanguage } from '../model/i18n.ts'
import { LangContext } from './contexto.ts'

export function IdiomaProvider({ children }: { children: ReactNode }) {
  // `?lang=en` en la URL (la demo de la web, capturas) manda desde el primer momento.
  const [lang, setLang] = useState(() =>
    setLanguage(new URLSearchParams(location.search).get('lang'), navigator.language),
  )
  const follow = useCallback((code: string | null | undefined) => {
    if (!code || code === currentLanguage()) return
    setLang(setLanguage(code, navigator.language))
  }, [])
  // También al abrir (`?lang=en` o el idioma del navegador), no solo al cambiarlo: lo leen
  // los lectores de pantalla y los buscadores.
  useEffect(() => {
    document.documentElement.lang = lang
  }, [lang])
  return <LangContext.Provider value={{ lang, follow }}>{children}</LangContext.Provider>
}
