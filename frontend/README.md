# brightclass frontend

This project uses Angular 22 and the FastAPI backend in `../backend`.

## Development server

Start the backend first on `http://127.0.0.1:8000`, then run:

```powershell
npm install
npm start
```

Open `http://localhost:4200/`. The Angular dev server automatically proxies `/api` requests to FastAPI using `proxy.conf.json`; the proxy is configured as the default for `ng serve` as well.

## Building

Run `npm run build` to create the production build in `dist/`. The development proxy is not required in production; route `/api` to the FastAPI service in the production hosting environment.
