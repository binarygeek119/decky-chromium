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

function getReactRootNode(): any {
  const root = document.getElementById("root");
  if (!root) return null;
  const key = Object.keys(root).find((k) => k.startsWith("__reactContainer$") || k.startsWith("__reactFiber$"));
  // @ts-ignore
  return key ? (root as any)[key] : null;
}

function findMenuNode() {
  // Try from react root
  const reactRoot = getReactRootNode();
  if (reactRoot) {
    const found = findInReactTree(reactRoot, (n: any) => n?.memoizedProps?.navID === "MainNavMenuContainer");
    if (found) return found;
  }

  // Fallback: walk fibers from nav elements
  const candidates = Array.from(document.querySelectorAll('[role="navigation"], nav, [class*="mainmenu"], [class*="MainMenu"]')) as any[];
  for (const el of candidates) {
    const key = Object.keys(el).find((k) => k.startsWith("__reactFiber$"));
    if (!key) continue;
    let fiber = el[key];
    for (let i = 0; i < 120 && fiber; i++) {
      if (fiber?.memoizedProps?.navID === "MainNavMenuContainer") return fiber;
      fiber = fiber.return;
    }
  }

  // Broad scan: walk from root fiber down a bit
  if (reactRoot) {
    let found: any = null;
    const walk = (node: any, depth: number) => {
      if (!node || found || depth > 3000) return;
      if (node?.memoizedProps?.navID === "MainNavMenuContainer") { found = node; return; }
      if (node.child) walk(node.child, depth + 1);
      if (node.sibling) walk(node.sibling, depth + 1);
    };
    walk(reactRoot, 0);
    if (found) return found;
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
            const isMenuItemElt = (e: any) => e?.props?.label && e?.props?.onFocus && e?.props?.route && e?.type?.toString;
            const menuItems = findInReactTree(ret2, (node: any) => Array.isArray(node) && node.some(isMenuItemElt)) as Array<any>;
            if (!menuItems) {
              console.log("[DeckyChromium] Menu patch: menu items not found");
              return ret2;
            }
            if (menuItems.some((m: any) => m?.key === "decky-chromium-browser")) return ret2;

            const itemIndexes = getMenuItemIndexes(menuItems);
            const menuItem = menuItems.find(isMenuItemElt) as { props: MainMenuItemProps; type: any };
            if (!menuItem) {
              console.log("[DeckyChromium] Menu patch: menu item template not found");
              return ret2;
            }
            console.log("[DeckyChromium] Menu patch: found items", itemIndexes.length);

            const useIconAsProp = !!menuItem.props.icon;
            const propsToAdd: any = {
              key: "decky-chromium-browser",
              route: "/library",
              label: "Chromium",
              onFocus: menuItem.props.onFocus,
              onActivate: opts.onClick,
              onClick: opts.onClick,
            };
            const iconEl = <FaChrome style={{ width: "1em", height: "1em" }} />;
            if (useIconAsProp) propsToAdd.icon = iconEl;

            const newItem = <menuItem.type {...propsToAdd}>{!useIconAsProp ? iconEl : null}</menuItem.type>;

            const pos = Math.max(1, Math.min(9, opts.getPosition() || 5));
            if (pos === 9) menuItems.splice(itemIndexes[itemIndexes.length - 1] + 1, 0, newItem);
            else menuItems.splice(itemIndexes[pos - 1] ?? 0, 0, newItem);

            console.log("[DeckyChromium] Menu patch: inserted item at pos", pos, "indexes", JSON.stringify(itemIndexes));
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
