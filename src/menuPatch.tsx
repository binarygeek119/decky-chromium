import { afterPatch, findInReactTree } from "decky-frontend-lib";
import { getReactTree, routePath } from "./init";
import { FaChrome } from "react-icons/fa";

export const patchMenu = () => {
  const menuNode = findInReactTree(getReactTree(), (node: any) => node?.memoizedProps?.navID == "MainNavMenuContainer");
  if (!menuNode || !menuNode.return?.type) {
    console.log("[DeckyChromium] menu node not found");
    return () => {};
  }
  const orig = menuNode.return.type;
  let patchedInnerMenu: any;
  const menuWrapper = (props: any) => {
    const ret = orig(props);
    if (!ret?.props?.children?.props?.children?.[0]?.type) return ret;
    if (patchedInnerMenu) {
      ret.props.children.props.children[0].type = patchedInnerMenu;
    } else {
      afterPatch(ret.props.children.props.children[0], "type", (_: any, ret2: any) => {
        const isMenuItemElt = (e: any) => e?.props && typeof e.props.route === "string" && e.props.label && typeof e.type !== "string";
        const menuItems = findInReactTree(ret2, (node: any) => Array.isArray(node) && node.some(isMenuItemElt)) as Array<any>;
        if (!menuItems) return ret2;
        if (menuItems.some((m: any) => m?.key === "decky-chromium-browser")) return ret2;
        const itemIndexes = menuItems.flatMap((item, index) => (item && item.$$typeof && item.type !== "div") ? index : []);
        const menuItem = menuItems.find(isMenuItemElt) as any;
        if (!menuItem) return ret2;
        const newItem = {
          ...menuItem,
          key: "decky-chromium-browser",
          props: {
            ...menuItem.props,
            route: routePath,
            label: "Chromium",
            icon: <FaChrome style={{ width: "1em", height: "1em" }} />,
            onActivate: undefined,
          }
        };
        delete newItem.props.active;
        menuItems.splice(itemIndexes[2] ?? 0, 0, newItem);
        return ret2;
      });
      patchedInnerMenu = ret.props.children.props.children[0].type;
    }
    return ret;
  };
  menuNode.return.type = menuWrapper;
  if (menuNode.return.alternate) menuNode.return.alternate.type = menuNode.return.type;
  return () => {
    menuNode.return.type = orig;
    if (menuNode.return.alternate) menuNode.return.alternate.type = menuNode.return.type;
  };
};
