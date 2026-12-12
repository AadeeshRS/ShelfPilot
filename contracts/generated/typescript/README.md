# Generated TypeScript client

`schema.d.ts` contains the generated paths, operations and wire types for
the v1.1.0 review candidate. Regenerate it from the repository root after
changing [OpenAPI](../../openapi.yaml). The client transport belongs to the
client integration slice.

~~~powershell
npx --yes openapi-typescript@7.10.1 contracts/openapi.yaml --array-length --output contracts/generated/typescript/schema.d.ts
npx --yes openapi-typescript@7.10.1 contracts/openapi.yaml --array-length --output contracts/generated/typescript/schema.d.ts --check
npx --yes --package typescript@5.9.3 tsc --strict --noEmit contracts/fixtures/types.ts
~~~
