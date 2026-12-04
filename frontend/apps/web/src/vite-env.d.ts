/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base da API em produção (docs/docker.md). Vazia em dev. */
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
