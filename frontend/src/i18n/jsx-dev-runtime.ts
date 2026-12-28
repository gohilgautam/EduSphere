/** The development version of jsx-runtime.ts. */
import * as react from "react/jsx-dev-runtime";
import { localize } from "./index";

export { Fragment, type JSX } from "react/jsx-dev-runtime";
export const jsxDEV: typeof react.jsxDEV = (type, props, ...rest) => react.jsxDEV(type, localize(props), ...rest);
