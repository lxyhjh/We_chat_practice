export default defineAppConfig({
  pages: [
    "pages/index/index",
    "pages/quiz/index",
    "pages/report/index",
  ],
  window: {
    backgroundTextStyle: "light",
    navigationBarBackgroundColor: "#086bdd",
    navigationBarTextStyle: "white",
    navigationBarTitleText: "星际学习闯关",
  },
  tabBar: {
    color: "#254571",
    selectedColor: "#082A70",
    backgroundColor: "#F8FCFF",
    borderStyle: "white",
    list: [
      {
        pagePath: "pages/index/index",
        text: "闯关",
        iconPath: "assets/tab-home.svg",
        selectedIconPath: "assets/tab-home-active.svg",
      },
    ],
  },
});
