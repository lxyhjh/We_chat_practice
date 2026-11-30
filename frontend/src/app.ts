import type { PropsWithChildren } from "react";
import Taro, { useError, useLaunch } from "@tarojs/taro";
import "./app.scss";

export default function App({ children }: PropsWithChildren) {
  useLaunch(() => {});
  useError((error) => {
    console.error("[MiniProgram runtime error]", error);
    if (process.env.NODE_ENV === "development") {
      Taro.showModal({
        title: "小程序运行错误",
        content: error.slice(0, 1000),
        showCancel: false,
      });
    }
  });
  return children;
}
