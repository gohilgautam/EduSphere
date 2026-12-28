/** React's own JSX functions, with text shown in the chosen language. Set as the JSX import source in tsconfig.json and vite.config.ts. */
import * as react from "react/jsx-runtime";
import { localize } from "./index";

export { Fragment, type JSX } from "react/jsx-runtime";
export const jsx: typeof react.jsx = (type, props, key) => react.jsx(type, localize(props), key);
export const jsxs: typeof react.jsxs = (type, props, key) => react.jsxs(type, localize(props), key);
