import { defineConfig } from "@tarojs/cli";
import devConfig from "./dev";
import prodConfig from "./prod";

export default defineConfig(async (merge) => {
  const baseConfig = {
    projectName: "chuangguan-fuxian",
    designWidth: 750,
    deviceRatio: {
      640: 2.34 / 2,
      750: 1,
      828: 1.81 / 2,
      375: 2,
    },
    sourceRoot: "src",
    outputRoot: "dist",
    framework: "react",
    compiler: "webpack5",
    cache: { enable: false },
    mini: {
      debugReact: process.env.NODE_ENV === "development",
      postcss: {
        pxtransform: { enable: true, config: {} },
        cssModules: { enable: false },
      },
    },
    h5: {
      publicPath: "/",
      staticDirectory: "static",
    },
  };
  const envConfig = process.env.NODE_ENV === "development" ? devConfig : prodConfig;
  return merge({}, baseConfig, envConfig);
});
