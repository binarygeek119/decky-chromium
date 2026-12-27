import { afterPatch, findInReactTree } from "@decky/ui";
import { ReactElement, FC } from "react";
import { FaChrome } from "react-icons/fa";

type MainMenuItemProps = {
  route: string;
  label: any;
  onFocus: () => void;
  icon?: ReactElement;
  onActivate?: () => void;
};

const getMenuItemIndexes = (items: any[]) =>
  items.flatMap((item, index) => (item && item.$$typeof && item.type !== "div" ? index : []));

export const patchMenu = (opts: { getPosition: () => number; getEnabled: () => boolean; onClick: () => void }) => {
  try {
    // @ts-ignore
    const tree = (window as any).DeckyPluginLoader?.routerHook?.routes ? null : null;
  } catch {}

  // Find main menu root via decky router tree
  // @ts-ignore
  const root = (window as any).__DECKY_MENU_ROOT__ || findInReactTree(
    // @ts-ignore
    (window as any).DeckyPluginLoader?.menuTree || (window as any).__DECKY_REACT_TREE__ || {},
    (n: any) => n?.memoizedProps?.navID === "MainNavMenuContainer"
  );

  // Fallback: try common decky approach
  let menuNode: any = root;
  if (!menuNode) {
    // try to locate via Fiber from DOM
    const nav = document.querySelector('[role="navigation"]') as any;
    const fiberKey = nav ? Object.keys(nav).find(k => k.startsWith("__reactFiber$")) : null;
    if (fiberKey) {
      let fiber = nav[fiberKey];
      for (let i = 0; i < 50 && fiber; i++) {
        if (fiber?.memoizedProps?.navID === "MainNavMenuContainer") { menuNode = fiber; break; }
        fiber = fiber.return;
      }
      // walk up further if needed
      if (!menuNode) {
        fiber = nav[fiberKey];
        for (let i = 0; i < 80 && fiber; i++) {
          if (fiber?.return?.type && fiber?.memoizedProps?.children) { /* noop */ }
          fiber = fiber.return;
        }
      }
    }
  }

  if (!menuNode || !menuNode.return?.type) {
    console.log("[DeckyChrome] Menu patch: could not find main menu root node");
    return () => {};
  }

  const orig = menuNode.return.type;
  let patchedInnerMenu: any;

  const menuWrapper = (props: any) => {
    const ret = orig(props);
    if (!opts.getEnabled()) return ret;
    if (!ret?.props?.children?.props?.children?.[0]?.type) return ret;

    if (patchedInnerMenu) {
      ret.props.children.props.children[0].type = patchedInnerMenu;
    } else {
      afterPatch(ret.props.children.props.children[0], "type", (_: any, ret2: any) => {
        try {
          const isMenuItemElt = (e: any) => e?.props?.label && e?.props?.onFocus && e?.props?.route && e?.type?.toString;
          const menuItems = findInReactTree(ret2, (node: any) => Array.isArray(node) && node.some(isMenuItemElt)) as Array<any>;
          if (!menuItems) return ret2;

          // Avoid duplicate
          if (menuItems.some((m: any) => m?.key === "decky-chrome-browser")) return ret2;

          const itemIndexes = getMenuItemIndexes(menuItems);
          const menuItem = menuItems.find(isMenuItemElt) as { props: MainMenuItemProps; type: FC<MainMenuItemProps> };
          if (!menuItem) return ret2;

          const newItem = (
            <menuItem.type
              key="decky-chrome-browser"
              route="/library"
              label="Browser"
              onFocus={menuItem.props.onFocus}
              onActivate={opts.onClick}
              icon={<FaChrome />}
            />
          );

          const pos = Math.max(1, Math.min(9, opts.getPosition() || 5));
          if (pos === 9) menuItems.splice(itemIndexes[itemIndexes.length - 1] + 1, 0, newItem);
          else menuItems.splice(itemIndexes[pos - 1] ?? itemIndexes[itemIndexes.length - 1], 0, newItem);
        } catch (e) {
          console.error("[DeckyChrome] menu patch error", e);
        }
        return ret2;
      });
      patchedInnerMenu = ret.props.children.props.children[0].type;
    }
    return ret;
  };

  menuNode.return.type = menuWrapper;
  if (menuNode.return.alternate) {
    menuNode.return.alternate.type = menuNode.return.type;
  }

  return () => {
    try {
      menuNode.return.type = orig;
      if (menuNode.return.alternate) menuNode.return.alternate.type = menuNode.return.type;
    } catch {}
  };
};
