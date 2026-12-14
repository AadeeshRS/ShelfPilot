import tseslint from "typescript-eslint";

export default [
  { ignores: ["**/.next/**", "**/android/**", "**/next-env.d.ts"] },
  ...tseslint.configs.recommended,
];
