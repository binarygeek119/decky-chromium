import { afterPatch, findModuleChild } from "decky-frontend-lib";
import { FaChrome } from "react-icons/fa";

let menuPatchApplied = false;
let originalRender: any = null;

export function patchMenu(launchBrowser: () => void) {
    if (menuPatchApplied) return;

    // Find the main menu component
    const MainMenu = findModuleChild((m) => {
        if (!m?.default) return null;
        const component = m.default;
        if (!component?.type) return null;
        
        // Look for the main menu bar component
        const renderStr = component.type.toString();
        if (renderStr.includes('QuickAccessMenu') || renderStr.includes('MainMenu')) {
            return component;
        }
        return null;
    });

    if (!MainMenu) {
        console.log('Could not find main menu component');
        return;
    }

    originalRender = MainMenu.type;
    
    // Patch the menu to add our browser icon
    afterPatch(MainMenu, 'type', (_: any, ret: any) => {
        // Find the menu items container
        const findMenuItems = (obj: any): any => {
            if (!obj) return null;
            
            // Look for the menu items array
            if (obj.props?.children && Array.isArray(obj.props.children)) {
                return obj;
            }
            
            if (obj.props?.children) {
                const found = findMenuItems(obj.props.children);
                if (found) return found;
            }
            
            return null;
        };

        const menuItems = findMenuItems(ret);
        
        if (menuItems && Array.isArray(menuItems.props.children)) {
            // Add our browser item to the menu
            const browserItem = {
                key: 'decky-chrome-browser',
                type: 'div',
                props: {
                    onClick: launchBrowser,
                    style: {
                        padding: '12px',
                        cursor: 'pointer',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '8px',
                        background: 'transparent',
                        transition: 'background 0.2s',
                    },
                    onMouseEnter: (e: any) => {
                        e.target.style.background = 'rgba(255, 255, 255, 0.1)';
                    },
                    onMouseLeave: (e: any) => {
                        e.target.style.background = 'transparent';
                    },
                },
                _children: [
                    {
                        type: FaChrome,
                        props: { size: 24 },
                    },
                    {
                        type: 'span',
                        props: {
                            style: { fontSize: '14px' }
                        },
                        _children: 'Open Browser'
                    }
                ]
            };

            // Insert at the beginning
            menuItems.props.children.unshift(browserItem);
        }

        return ret;
    });

    menuPatchApplied = true;
    console.log('Menu patch applied successfully');
}

export function unpatchMenu() {
    if (originalRender) {
        // Restore original render function
        menuPatchApplied = false;
        originalRender = null;
    }
}
