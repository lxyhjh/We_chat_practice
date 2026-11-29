import { defineConfig } from "@tarojs/cli";

export default defineConfig({
  env: { NODE_ENV: '"development"' },
  defineConstants: {
    API_BASE_URL: '"http://127.0.0.1:8000/api/v1"',
  },
  mini: {},
});
