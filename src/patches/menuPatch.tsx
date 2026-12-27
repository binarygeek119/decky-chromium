import { afterPatch, findInReactTree } from "@decky/ui";
import { FC } from "react";
import { FaChrome } from "react-icons/fa";

type MainMenuItemProps = {
  route: string;
  label: any;
  onFocus?: () => void;
  onGamepadFocus?: () => void;
  icon?: any;
  onActivate?: () => void;
};

const getMenuItemIndexes = (items: any[]) =>
  items.flatMap((item, index) => (item && item.$$typeof && item.type !== "div" ? index : []));

function getReactRootNode(): any {
  const root = document.getElementById("root") as any;
  if (!root) return null;
  const key = Object.keys(root).find((k) => k.startsWith("__reactContainer$") || k.startsWith("__reactFiber$"));
  return key ? root[key] : null;
}

function findMenuNode() {
  const reactRoot = getReactRootNode();
  if (reactRoot) {
    const found = findInReactTree(reactRoot, (n: any) => n?.memoizedProps?.navID === "MainNavMenuContainer");
    if (found) return found;
  }
  const candidates = Array.from(document.querySelectorAll('[role="navigation"], nav')) as any[];
  for (const el of candidates) {
    const key = Object.keys(el).find((k) => k.startsWith("__reactFiber$"));
    if (!key) continue;
    let fiber = el[key];
    for (let i = 0; i < 120 && fiber; i++) {
      if (fiber?.memoizedProps?.navID === "MainNavMenuContainer") return fiber;
      fiber = fiber.return;
    }
  }
  return null;
}

export const patchMenu = (opts: { getPosition: () => number; getEnabled: () => boolean; onClick: () => void }) => {
  let unpatch = () => {};
  let cancelled = false;

  const attempt = () => {
    if (cancelled) return;
    const menuNode = findMenuNode();
    if (!menuNode || !menuNode.return?.type) {
      console.log("[DeckyChromium] Menu patch: menu node not found, retrying...");
      setTimeout(attempt, 2000);
      return;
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
            const isMenuItemElt = (e: any) =>
              e?.props && typeof e.props.route === "string" && e.props.label && typeof e.type !== "string";

            const menuItems = findInReactTree(ret2, (node: any) => Array.isArray(node) && node.some(isMenuItemElt)) as Array<any>;
            if (!menuItems) {
              console.log("[DeckyChromium] Menu patch: menu items not found");
              return ret2;
            }
            if (menuItems.some((m: any) => m?.key === "decky-chromium-browser")) return ret2;

            const itemIndexes = getMenuItemIndexes(menuItems);
            const menuItem = menuItems.find(isMenuItemElt) as any;
            if (!menuItem) {
              console.log("[DeckyChromium] Menu patch: menu item template not found");
              return ret2;
            }

            const propsToAdd: any = {
              ...menuItem.props,
              key: "decky-chromium-browser",
              route: "/decky-chromium",
              label: "Chromium",
              icon: <FaChrome style={{ width: "1em", height: "1em" }} />,
              onActivate: opts.onClick,
              onClick: opts.onClick,
              onGamepadFocus: menuItem.props.onGamepadFocus,
            };
            delete propsToAdd.active;
            delete propsToAdd.routeState;
            delete propsToAdd.onSecondaryActionDescription;
            delete propsToAdd.onSecondaryButton;

            const newItem = { ...menuItem, key: "decky-chromium-browser", props: propsToAdd };
            const pos = Math.max(1, Math.min(9, opts.getPosition() || 5));
            const idx = (pos === 9)
              ? (itemIndexes[itemIndexes.length - 1] + 1)
              : (itemIndexes[Math.max(0, pos - 1)] ?? 0);
            menuItems.splice(idx, 0, newItem);

            console.log("[DeckyChromium] Menu patch: inserted item at pos", pos, "idx", idx, "count", itemIndexes.length);
          } catch (e) {
            console.error("[DeckyChromium] menu patch error", e);
          }
          return ret2;
        });
        patchedInnerMenu = ret.props.children.props.children[0].type;
      }
      return ret;
    };

    menuNode.return.type = menuWrapper;
    if (menuNode.return.alternate) menuNode.return.alternate.type = menuNode.return.type;

    console.log("[DeckyChromium] Menu patch applied");
    unpatch = () => {
      try {
        menuNode.return.type = orig;
        if (menuNode.return.alternate) menuNode.return.alternate.type = menuNode.return.type;
      } catch {}
    };
  };

  attempt();
  return () => { cancelled = true; try { unpatch(); } catch {} };
};
