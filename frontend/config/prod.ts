import { defineConfig } from "@tarojs/cli";

export default defineConfig({
  env: { NODE_ENV: '"production"' },
  defineConstants: {
    API_BASE_URL: '"https://your-domain.example/api/v1"',
  },
  mini: {},
});
