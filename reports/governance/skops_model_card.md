
# Model description

CarbonCalc Champion (Ridge Regression, Registry v1) for next-day Indian domestic electricity forecasting (Meter BR28, Bareilly, UP).

## Intended uses & limitations

[More Information Needed]

## Training Procedure

[More Information Needed]

### Hyperparameters

<details>
<summary> Click to expand </summary>

| Hyperparameter | Value  |
| :------------: | :----: |
|     alpha      |  1.0   |
|     copy_X     |  True  |
| fit_intercept  |  True  |
|    max_iter    |  None  |
|    positive    | False  |
|  random_state  |   42   |
|     solver     |  auto  |
|      tol       | 0.0001 |

</details>

### Model Plot

<style>.sk-global {/* Definition of color scheme common for light and dark mode */--sklearn-color-text: #000;--sklearn-color-text-muted: #666;--sklearn-color-line: gray;/* Definition of color scheme for unfitted estimators */--sklearn-color-unfitted-level-0: #fff5e6;--sklearn-color-unfitted-level-1: #f6e4d2;--sklearn-color-unfitted-level-2: #ffe0b3;--sklearn-color-unfitted-level-3: chocolate;/* Definition of color scheme for fitted estimators */--sklearn-color-fitted-level-0: #f0f8ff;--sklearn-color-fitted-level-1: #d4ebff;--sklearn-color-fitted-level-2: #b3dbfd;--sklearn-color-fitted-level-3: cornflowerblue;
}.sk-global.light {/* Specific color for light theme */--sklearn-color-text-on-default-background: black;--sklearn-color-background: white;--sklearn-color-border-box: black;--sklearn-color-icon: #696969;
}.sk-global.dark {--sklearn-color-text-on-default-background: white;--sklearn-color-background: #111;--sklearn-color-border-box: white;--sklearn-color-icon: #878787;
}.sk-global {color: var(--sklearn-color-text);
}.sk-global pre {padding: 0;
}.sk-global input.sk-hidden--visually {border: 0;clip-path: inset(100%);height: 1px;margin: -1px;overflow: hidden;padding: 0;position: absolute;width: 1px;
}.sk-global div.sk-dashed-wrapped {border: 1px dashed var(--sklearn-color-line);margin: 0 0.4em 0.5em 0.4em;box-sizing: border-box;padding-bottom: 0.4em;background-color: var(--sklearn-color-background);
}.sk-global div.sk-container {/* jupyter's `normalize.less` sets `[hidden] { display: none; }`but bootstrap.min.css set `[hidden] { display: none !important; }`so we also need the `!important` here to be able to override thedefault hidden behavior on the sphinx rendered scikit-learn.org.See: https://github.com/scikit-learn/scikit-learn/issues/21755 */display: inline-block !important;position: relative;
}.sk-global div.sk-text-repr-fallback {display: none;
}div.sk-parallel-item,
div.sk-serial,
div.sk-item {/* draw centered vertical line to link estimators */background-image: linear-gradient(var(--sklearn-color-text-on-default-background), var(--sklearn-color-text-on-default-background));background-size: 2px 100%;background-repeat: no-repeat;background-position: center center;
}/* Parallel-specific style estimator block */.sk-global div.sk-parallel-item::after {content: "";width: 100%;border-bottom: 2px solid var(--sklearn-color-text-on-default-background);flex-grow: 1;
}.sk-global div.sk-parallel {display: flex;align-items: stretch;justify-content: center;background-color: var(--sklearn-color-background);position: relative;
}.sk-global div.sk-parallel-item {display: flex;flex-direction: column;
}.sk-global div.sk-parallel-item:first-child::after {align-self: flex-end;width: 50%;
}.sk-global div.sk-parallel-item:last-child::after {align-self: flex-start;width: 50%;
}.sk-global div.sk-parallel-item:only-child::after {width: 0;
}/* Serial-specific style estimator block */.sk-global div.sk-serial {display: flex;flex-direction: column;align-items: center;background-color: var(--sklearn-color-background);padding-right: 1em;padding-left: 1em;
}/* Toggleable style: style used for estimator/Pipeline/ColumnTransformer box that is
clickable and can be expanded/collapsed.
- Pipeline and ColumnTransformer use this feature and define the default style
- Estimators will overwrite some part of the style using the `sk-estimator` class
*//* Pipeline and ColumnTransformer style (default) */.sk-global div.sk-toggleable {/* Default theme specific background. It is overwritten whether we have aspecific estimator or a Pipeline/ColumnTransformer */background-color: var(--sklearn-color-background);
}/* Toggleable label */
.sk-global label.sk-toggleable__label {cursor: pointer;display: flex;width: 100%;margin-bottom: 0;padding: 0.5em;box-sizing: border-box;text-align: center;align-items: center;justify-content: center;gap: 0.5em;
}.sk-global label.sk-toggleable__label .caption {font-size: 0.6rem;font-weight: lighter;color: var(--sklearn-color-text-muted);
}.sk-global label.sk-toggleable__label-arrow:before {/* Arrow on the left of the label */content: "▸";float: left;margin-right: 0.25em;color: var(--sklearn-color-icon);
}.sk-global label.sk-toggleable__label-arrow:hover:before {color: var(--sklearn-color-text);
}/* Toggleable content - dropdown */.sk-global div.sk-toggleable__content {display: none;text-align: left;/* unfitted */background-color: var(--sklearn-color-unfitted-level-0);
}.sk-global div.sk-toggleable__content.fitted {/* fitted */background-color: var(--sklearn-color-fitted-level-0);
}.sk-global div.sk-toggleable__content pre {margin: 0.2em;border-radius: 0.25em;color: var(--sklearn-color-text);/* unfitted */background-color: var(--sklearn-color-unfitted-level-0);
}.sk-global div.sk-toggleable__content.fitted pre {/* unfitted */background-color: var(--sklearn-color-fitted-level-0);
}.sk-global input.sk-toggleable__control:checked~div.sk-toggleable__content {/* Expand drop-down */display: block;width: 100%;overflow: visible;
}.sk-global input.sk-toggleable__control:checked~label.sk-toggleable__label-arrow:before {content: "▾";
}/* Pipeline/ColumnTransformer-specific style */.sk-global div.sk-label input.sk-toggleable__control:checked~label.sk-toggleable__label {color: var(--sklearn-color-text);background-color: var(--sklearn-color-unfitted-level-2);
}.sk-global div.sk-label.fitted input.sk-toggleable__control:checked~label.sk-toggleable__label {background-color: var(--sklearn-color-fitted-level-2);
}/* Estimator-specific style *//* Colorize estimator box */
.sk-global div.sk-estimator input.sk-toggleable__control:checked~label.sk-toggleable__label {/* unfitted */background-color: var(--sklearn-color-unfitted-level-2);
}.sk-global div.sk-estimator.fitted input.sk-toggleable__control:checked~label.sk-toggleable__label {/* fitted */background-color: var(--sklearn-color-fitted-level-2);
}.sk-global div.sk-label label.sk-toggleable__label,
.sk-global div.sk-label label {/* The background is the default theme color */color: var(--sklearn-color-text-on-default-background);
}/* On hover, darken the color of the background */
.sk-global div.sk-label:hover label.sk-toggleable__label {color: var(--sklearn-color-text);background-color: var(--sklearn-color-unfitted-level-2);
}/* Label box, darken color on hover, fitted */
.sk-global div.sk-label.fitted:hover label.sk-toggleable__label.fitted {color: var(--sklearn-color-text);background-color: var(--sklearn-color-fitted-level-2);
}/* Estimator label */.sk-global div.sk-label label {font-family: monospace;font-weight: bold;line-height: 1.2em;
}.sk-global div.sk-label-container {text-align: center;
}/* Estimator-specific */
.sk-global div.sk-estimator {font-family: monospace;border: 1px dotted var(--sklearn-color-border-box);border-radius: 0.25em;box-sizing: border-box;margin-bottom: 0.5em;/* unfitted */background-color: var(--sklearn-color-unfitted-level-0);
}.sk-global div.sk-estimator.fitted {/* fitted */background-color: var(--sklearn-color-fitted-level-0);
}/* on hover */
.sk-global div.sk-estimator:hover {/* unfitted */background-color: var(--sklearn-color-unfitted-level-2);
}.sk-global div.sk-estimator.fitted:hover {/* fitted */background-color: var(--sklearn-color-fitted-level-2);
}/* Specification for estimator info (e.g. "i" and "?") *//* Common style for "i" and "?" */.sk-estimator-doc-link,
a:link.sk-estimator-doc-link,
a:visited.sk-estimator-doc-link {float: right;font-size: smaller;line-height: 1em;font-family: monospace;background-color: var(--sklearn-color-unfitted-level-0);border-radius: 1em;height: 1em;width: 1em;text-decoration: none !important;margin-left: 0.5em;text-align: center;/* unfitted */border: var(--sklearn-color-unfitted-level-3) 1pt solid;color: var(--sklearn-color-unfitted-level-3);
}.sk-estimator-doc-link.fitted,
a:link.sk-estimator-doc-link.fitted,
a:visited.sk-estimator-doc-link.fitted {/* fitted */background-color: var(--sklearn-color-fitted-level-0);border: var(--sklearn-color-fitted-level-3) 1pt solid;color: var(--sklearn-color-fitted-level-3);
}/* On hover */
div.sk-estimator:hover .sk-estimator-doc-link:hover,
.sk-estimator-doc-link:hover,
div.sk-label-container:hover .sk-estimator-doc-link:hover,
.sk-estimator-doc-link:hover {/* unfitted */background-color: var(--sklearn-color-unfitted-level-3);border: var(--sklearn-color-fitted-level-0) 1pt solid;color: var(--sklearn-color-unfitted-level-0);text-decoration: none;
}div.sk-estimator.fitted:hover .sk-estimator-doc-link.fitted:hover,
.sk-estimator-doc-link.fitted:hover,
div.sk-label-container:hover .sk-estimator-doc-link.fitted:hover,
.sk-estimator-doc-link.fitted:hover {/* fitted */background-color: var(--sklearn-color-fitted-level-3);border: var(--sklearn-color-fitted-level-0) 1pt solid;color: var(--sklearn-color-fitted-level-0);text-decoration: none;
}/* Span, style for the box shown on hovering the info icon */
.sk-estimator-doc-link span {display: none;z-index: 9999;position: relative;font-weight: normal;right: .2ex;padding: .5ex;margin: .5ex;width: min-content;min-width: 20ex;max-width: 50ex;color: var(--sklearn-color-text);box-shadow: 2pt 2pt 4pt #999;/* unfitted */background: var(--sklearn-color-unfitted-level-0);border: .5pt solid var(--sklearn-color-unfitted-level-3);
}.sk-estimator-doc-link.fitted span {/* fitted */background: var(--sklearn-color-fitted-level-0);border: var(--sklearn-color-fitted-level-3);
}.sk-estimator-doc-link:hover span {display: block;
}/* "?"-specific style due to the `<a>` HTML tag */.sk-global a.estimator_doc_link {float: right;font-size: 1rem;line-height: 1em;font-family: monospace;background-color: var(--sklearn-color-unfitted-level-0);border-radius: 1rem;height: 1rem;width: 1rem;text-decoration: none;/* unfitted */color: var(--sklearn-color-unfitted-level-1);border: var(--sklearn-color-unfitted-level-1) 1pt solid;
}.sk-global a.estimator_doc_link.fitted {/* fitted */background-color: var(--sklearn-color-fitted-level-0);border: var(--sklearn-color-fitted-level-1) 1pt solid;color: var(--sklearn-color-fitted-level-1);
}/* On hover */
.sk-global a.estimator_doc_link:hover {/* unfitted */background-color: var(--sklearn-color-unfitted-level-3);color: var(--sklearn-color-background);text-decoration: none;
}.sk-global a.estimator_doc_link.fitted:hover {/* fitted */background-color: var(--sklearn-color-fitted-level-3);
}.sk-top-container.sk-global {/* pydata-sphinx-theme hides overflow, so scrolling is disabled.We need to set it to !important and add tabindex="0" in the HTMLto allow keyboard-only users to navigate the display. */overflow-x: scroll !important;max-width: 100%;
}.estimator-table {font-family: monospace;
}.estimator-table summary {padding: .5rem;cursor: pointer;
}.estimator-table summary::marker {font-size: 0.7rem;
}.estimator-table details[open] {padding-left: 0.1rem;padding-right: 0.1rem;padding-bottom: 0.3rem;
}.estimator-table .parameters-table {margin-left: auto !important;margin-right: auto !important;margin-top: 0;
}.estimator-table .parameters-table tr:nth-child(odd) {background-color: #fff;
}.estimator-table .parameters-table tr:nth-child(even) {background-color: #f6f6f6;
}.estimator-table .parameters-table tr:hover td {background-color: #e0e0e0;
}.estimator-table table :is(td, th) {border: 1px solid rgba(106, 105, 104, 0.232);
}/*`table td`is set in notebook with right text-align.We need to overwrite it.
*/
.estimator-table table td.param {text-align: left;position: relative;padding: 0;
}.user-set td {color:rgb(255, 94, 0);text-align: left !important;
}.user-set td.value {color:rgb(255, 94, 0);background-color: transparent;
}.default td, .estimator-table th {color: black;text-align: left !important;
}.user-set td i,
.default td i {color: black;
}td.fitted-att-type {white-space: preserve nowrap;
}/*Styles for parameter documentation linksWe need styling for visited so jupyter doesn't overwrite it
*/
a.param-doc-link,
a.param-doc-link:link,
a.param-doc-link:visited {text-decoration: underline dashed;text-underline-offset: .3em;color: inherit;display: block;padding: .5em;
}@supports(anchor-name: --doc-link) {a.param-doc-link,a.param-doc-link:link,a.param-doc-link:visited {anchor-name: --doc-link;}
}/* "hack" to make the entire area of the cell containing the link clickable */
a.param-doc-link::before {position: absolute;content: "";inset: 0;
}.param-doc-description {display: none;position: absolute;z-index: 9999;left: 0;padding: .5ex;margin-left: 1.5em;color: var(--sklearn-color-text);box-shadow: .3em .3em .4em #999;width: max-content;text-align: left;max-height: 10em;overflow-y: auto;/* unfitted */background: var(--sklearn-color-unfitted-level-0);border: thin solid var(--sklearn-color-unfitted-level-3);
}@supports(position-area: center right) {.param-doc-description {position-area: center right;position: fixed;margin-left: 0;}
}/* Fitted state for parameter tooltips */
.fitted .param-doc-description {/* fitted */background: var(--sklearn-color-fitted-level-0);border: thin solid var(--sklearn-color-fitted-level-3);
}.param-doc-link:hover .param-doc-description {display: block;
}.copy-paste-icon {background-image: url(data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA0NDggNTEyIj48IS0tIUZvbnQgQXdlc29tZSBGcmVlIDYuNy4yIGJ5IEBmb250YXdlc29tZSAtIGh0dHBzOi8vZm9udGF3ZXNvbWUuY29tIExpY2Vuc2UgLSBodHRwczovL2ZvbnRhd2Vzb21lLmNvbS9saWNlbnNlL2ZyZWUgQ29weXJpZ2h0IDIwMjUgRm9udGljb25zLCBJbmMuLS0+PHBhdGggZD0iTTIwOCAwTDMzMi4xIDBjMTIuNyAwIDI0LjkgNS4xIDMzLjkgMTQuMWw2Ny45IDY3LjljOSA5IDE0LjEgMjEuMiAxNC4xIDMzLjlMNDQ4IDMzNmMwIDI2LjUtMjEuNSA0OC00OCA0OGwtMTkyIDBjLTI2LjUgMC00OC0yMS41LTQ4LTQ4bDAtMjg4YzAtMjYuNSAyMS41LTQ4IDQ4LTQ4ek00OCAxMjhsODAgMCAwIDY0LTY0IDAgMCAyNTYgMTkyIDAgMC0zMiA2NCAwIDAgNDhjMCAyNi41LTIxLjUgNDgtNDggNDhMNDggNTEyYy0yNi41IDAtNDgtMjEuNS00OC00OEwwIDE3NmMwLTI2LjUgMjEuNS00OCA0OC00OHoiLz48L3N2Zz4=);background-repeat: no-repeat;background-size: 14px 14px;background-position: 0;display: inline-block;width: 14px;height: 14px;cursor: pointer;border: none;padding: 0;background-color: transparent;
}.copy-paste-icon:focus-visible {outline: 1px solid currentColor;outline-offset: 1px;
}.features {font-family: monospace;cursor: pointer;background-color: var(--sklearn-color-unfitted-level-0);border: 1px dotted var(--sklearn-color-border-box);border-radius: .20em;margin-bottom: 0.5em;font-size: inherit; /* Needed for jupyter */
}.features.fitted {background-color: var(--sklearn-color-fitted-level-0);
}.features summary {cursor: pointer;display: flex;margin-bottom: 0;text-align: center;align-items: center;justify-content: center;gap: 0.5em;padding: .25em;
}.features details[open] > summary {color: var(--sklearn-color-text);background-color: var(--sklearn-color-unfitted-level-2);border-radius: .20em 0 0 0;
}.features.fitted details[open] > summary {background-color: var(--sklearn-color-fitted-level-2);border-radius: .20em 0 0 0;
}.features details > summary .arrow::before {content: "▸";color: grey;
}.features details[open] > summary .arrow::before {content: "▾";
}.features details:hover > summary {margin: 0;background-color: var(--sklearn-color-unfitted-level-2);
}.features.fitted details:hover > summary {margin: 0;background-color: var(--sklearn-color-fitted-level-2);
}.features .features-container {max-height: 10em;overflow: auto;scrollbar-width: thin;padding: .25em 0.1rem;background-color: var(--sklearn-color-unfitted-level-0);border-radius: 0 0 .5em .5em;
}.features.fitted .features-container {background-color: var(--sklearn-color-fitted-level-0);
}.features .image-container {block-size: 1em;inline-size: 1em;padding: 0;margin: 0%;display: flex;justify-content: center;align-items: center;
}.features .copy-paste-icon {background-size: 1em 1em;width: 1em;height: 1em;filter: grayscale(100%) opacity(60%);
}.features .features-container table {width: 100%;margin: 0.01em;
}.features .features-container table tr:nth-child(odd) {background-color: #fff;
}.features .features-container table tr:nth-child(even) {background-color: #f6f6f6;
}.features .features-container table tr:hover {background-color: #e0e0e0;
}.features .features-container table {table-layout: inherit;
}.features .features-container table td {text-align: left;padding: 0 0.5em;border: 1px solid rgba(106, 105, 104, 0.232);white-space: nowrap;color: var(--sklearn-color-text);
}.total_features {display: flex;justify-content: center;margin-top: 0.5em;
}
</style><body><div id="sk-container-id-1" tabindex="0" class="sk-top-container sk-global"><div class="sk-text-repr-fallback"><pre>Ridge(random_state=42)</pre><b>In a Jupyter environment, please rerun this cell to show the HTML representation or trust the notebook. <br />On GitHub, the HTML representation is unable to render, please try loading this page with nbviewer.org.</b></div><div class="sk-container" hidden><div class="sk-item"><div class="sk-estimator fitted sk-toggleable"><input class="sk-toggleable__control sk-hidden--visually sk-global" id="sk-estimator-id-1" type="checkbox" checked><label for="sk-estimator-id-1" class="sk-toggleable__label fitted sk-toggleable__label-arrow"><div><div>Ridge</div></div><div><a class="sk-estimator-doc-link fitted" rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html">?<span>Documentation for Ridge</span></a><span class="sk-estimator-doc-link fitted">i<span>Fitted</span></span></div></label><div class="sk-toggleable__content fitted" data-param-prefix=""><div class="estimator-table"><details><summary>Parameters</summary><table class="parameters-table"><tbody><tr class="user-set"><td><button type="button" class="copy-paste-icon"aria-label="Copy random_state to clipboard"onclick="copyToClipboard('random_state',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-random_state;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=random_state,-int%2C%20RandomState%20instance%2C%20default%3DNone">random_state<span class="param-doc-description"style="position-anchor: --doc-link-random_state;">random_state: int, RandomState instance, default=None<br><br>Used when ``solver`` == &#x27;sag&#x27; or &#x27;saga&#x27; to shuffle the data.<br>See :term:`Glossary &lt;random_state&gt;` for details.<br><br>.. versionadded:: 0.17<br>   `random_state` to support Stochastic Average Gradient.</span></a></td><td class="value">42</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy alpha to clipboard"onclick="copyToClipboard('alpha',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-alpha;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=alpha,-float%20or%20array-like%20of%20shape%20%28n_targets%2C%29%2C%20default%3D1.0">alpha<span class="param-doc-description"style="position-anchor: --doc-link-alpha;">alpha: float or array-like of shape (n_targets,), default=1.0<br><br>Constant that multiplies the L2 term, controlling regularization<br>strength. `alpha` must be a non-negative float i.e. in `[0, inf)`.<br><br>When `alpha = 0`, the objective is equivalent to ordinary least<br>squares, solved by the :class:`LinearRegression` object. For numerical<br>reasons, using `alpha = 0` with the `Ridge` object is not advised.<br>Instead, you should use the :class:`LinearRegression` object.<br><br>If an array is passed, penalties are assumed to be specific to the<br>targets. Hence they must correspond in number.<br><br>See :ref:`sphx_glr_auto_examples_linear_model_plot_ridge_coeffs.py`<br>for an illustration of the effect of alpha on the model coefficients.</span></a></td><td class="value">1.0</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy fit_intercept to clipboard"onclick="copyToClipboard('fit_intercept',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-fit_intercept;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=fit_intercept,-bool%2C%20default%3DTrue">fit_intercept<span class="param-doc-description"style="position-anchor: --doc-link-fit_intercept;">fit_intercept: bool, default=True<br><br>Whether to fit the intercept for this model. If set<br>to false, no intercept will be used in calculations<br>(i.e. ``X`` and ``y`` are expected to be centered).</span></a></td><td class="value">True</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy copy_X to clipboard"onclick="copyToClipboard('copy_X',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-copy_X;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=copy_X,-bool%2C%20default%3DTrue">copy_X<span class="param-doc-description"style="position-anchor: --doc-link-copy_X;">copy_X: bool, default=True<br><br>If True, X will be copied; else, it may be overwritten.</span></a></td><td class="value">True</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy max_iter to clipboard"onclick="copyToClipboard('max_iter',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-max_iter;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=max_iter,-int%2C%20default%3DNone">max_iter<span class="param-doc-description"style="position-anchor: --doc-link-max_iter;">max_iter: int, default=None<br><br>Maximum number of iterations for conjugate gradient solver.<br>For &#x27;sparse_cg&#x27; and &#x27;lsqr&#x27; solvers, the default value is determined<br>by scipy.sparse.linalg. For &#x27;sag&#x27; solver, the default value is 1000.<br>For &#x27;lbfgs&#x27; solver, the default value is 15000.</span></a></td><td class="value">None</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy tol to clipboard"onclick="copyToClipboard('tol',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-tol;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=tol,-float%2C%20default%3D1e-4">tol<span class="param-doc-description"style="position-anchor: --doc-link-tol;">tol: float, default=1e-4<br><br>The precision of the solution (`coef_`) is determined by `tol` which<br>specifies a different convergence criterion for each solver:<br><br>- &#x27;svd&#x27;: `tol` has no impact.<br><br>- &#x27;cholesky&#x27;: `tol` has no impact.<br><br>- &#x27;sparse_cg&#x27;: norm of residuals smaller than `tol`.<br><br>- &#x27;lsqr&#x27;: `tol` is set as atol and btol of scipy.sparse.linalg.lsqr,<br>  which control the norm of the residual vector in terms of the norms of<br>  matrix and coefficients.<br><br>- &#x27;sag&#x27; and &#x27;saga&#x27;: relative change of coef smaller than `tol`.<br><br>- &#x27;lbfgs&#x27;: maximum of the absolute (projected) gradient=max|residuals|<br>  smaller than `tol`.<br><br>.. versionchanged:: 1.2<br>   Default value changed from 1e-3 to 1e-4 for consistency with other linear<br>   models.</span></a></td><td class="value">0.0001</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy solver to clipboard"onclick="copyToClipboard('solver',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-solver;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=solver,-%7B%27auto%27%2C%20%27svd%27%2C%20%27cholesky%27%2C%20%27lsqr%27%2C%20%27sparse_cg%27%2C%20%20%20%20%20%20%20%20%20%20%20%20%20%27sag%27%2C%20%27saga%27%2C%20%27lbfgs%27%7D%2C%20default%3D%27auto%27">solver<span class="param-doc-description"style="position-anchor: --doc-link-solver;">solver: {&#x27;auto&#x27;, &#x27;svd&#x27;, &#x27;cholesky&#x27;, &#x27;lsqr&#x27;, &#x27;sparse_cg&#x27;,             &#x27;sag&#x27;, &#x27;saga&#x27;, &#x27;lbfgs&#x27;}, default=&#x27;auto&#x27;<br><br>Solver to use in the computational routines:<br><br>- &#x27;auto&#x27; chooses the solver automatically based on the type of data.<br><br>- &#x27;svd&#x27; uses a Singular Value Decomposition of X to compute the Ridge<br>  coefficients. It is the most stable solver, in particular more stable<br>  for singular matrices than &#x27;cholesky&#x27; at the cost of being slower.<br><br>- &#x27;cholesky&#x27; uses the standard :func:`scipy.linalg.solve` function to<br>  obtain a closed-form solution.<br><br>- &#x27;sparse_cg&#x27; uses the conjugate gradient solver as found in<br>  :func:`scipy.sparse.linalg.cg`. As an iterative algorithm, this solver is<br>  more appropriate than &#x27;cholesky&#x27; for large-scale data<br>  (possibility to set `tol` and `max_iter`).<br><br>- &#x27;lsqr&#x27; uses the dedicated regularized least-squares routine<br>  :func:`scipy.sparse.linalg.lsqr`. It is the fastest and uses an iterative<br>  procedure.<br><br>- &#x27;sag&#x27; uses a Stochastic Average Gradient descent, and &#x27;saga&#x27; uses<br>  its improved, unbiased version named SAGA. Both methods also use an<br>  iterative procedure, and are often faster than other solvers when<br>  both n_samples and n_features are large. Note that &#x27;sag&#x27; and<br>  &#x27;saga&#x27; fast convergence is only guaranteed on features with<br>  approximately the same scale. You can preprocess the data with a<br>  scaler from :mod:`sklearn.preprocessing`.<br><br>- &#x27;lbfgs&#x27; uses L-BFGS-B algorithm implemented in<br>  :func:`scipy.optimize.minimize`. It can be used only when `positive`<br>  is True.<br><br>All solvers except &#x27;svd&#x27; support both dense and sparse data. However, only<br>&#x27;lsqr&#x27;, &#x27;sag&#x27;, &#x27;sparse_cg&#x27;, and &#x27;lbfgs&#x27; support sparse input when<br>`fit_intercept` is True.<br><br>.. versionadded:: 0.17<br>   Stochastic Average Gradient descent solver.<br>.. versionadded:: 0.19<br>   SAGA solver.</span></a></td><td class="value">&#x27;auto&#x27;</td></tr><tr class="default"><td><button type="button" class="copy-paste-icon"aria-label="Copy positive to clipboard"onclick="copyToClipboard('positive',this.parentElement.nextElementSibling)"></button></td><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-positive;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=positive,-bool%2C%20default%3DFalse">positive<span class="param-doc-description"style="position-anchor: --doc-link-positive;">positive: bool, default=False<br><br>When set to ``True``, forces the coefficients to be positive.<br>Only &#x27;lbfgs&#x27; solver is supported in this case.</span></a></td><td class="value">False</td></tr></tbody></table></details></div><div class="estimator-table"><details><summary>Fitted attributes</summary><table class="parameters-table"><tbody><tr><th>Name</th><th>Type</th><th>Value</th></tr><tr class="default"><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-coef_;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=coef_,-ndarray%20of%20shape%20%28n_features%2C%29%20or%20%28n_targets%2C%20n_features%29">coef_<span class="param-doc-description"style="position-anchor: --doc-link-coef_;">coef_: ndarray of shape (n_features,) or (n_targets, n_features)<br><br>Weight vector(s).</span></a></td><td class="fitted-att-type">ndarray[float64](5,)</td><td>[ 0.55,-0.04, 0.48,-0.  ,-0.01]</td></tr><tr class="default"><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-feature_names_in_;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=feature_names_in_,-ndarray%20of%20shape%20%28n_features_in_%2C%29">feature_names_in_<span class="param-doc-description"style="position-anchor: --doc-link-feature_names_in_;">feature_names_in_: ndarray of shape (`n_features_in_`,)<br><br>Names of features seen during :term:`fit`. Defined only when `X`<br>has feature names that are all strings.<br><br>.. versionadded:: 1.0</span></a></td><td class="fitted-att-type">ndarray[object](5,)</td><td>[&#x27;lag_1&#x27;,&#x27;lag_7&#x27;,&#x27;rolling_mean_7&#x27;,&#x27;day_of_week&#x27;,&#x27;month&#x27;]</td></tr><tr class="default"><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-intercept_;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=intercept_,-float%20or%20ndarray%20of%20shape%20%28n_targets%2C%29">intercept_<span class="param-doc-description"style="position-anchor: --doc-link-intercept_;">intercept_: float or ndarray of shape (n_targets,)<br><br>Independent term in decision function. Set to 0.0 if<br>``fit_intercept = False``.</span></a></td><td class="fitted-att-type">float64</td><td>0.1482</td></tr><tr class="default"><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-n_features_in_;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=n_features_in_,-int">n_features_in_<span class="param-doc-description"style="position-anchor: --doc-link-n_features_in_;">n_features_in_: int<br><br>Number of features seen during :term:`fit`.<br><br>.. versionadded:: 0.24</span></a></td><td class="fitted-att-type">int</td><td>5</td></tr><tr class="default"><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-n_iter_;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=n_iter_,-None%20or%20ndarray%20of%20shape%20%28n_targets%2C%29">n_iter_<span class="param-doc-description"style="position-anchor: --doc-link-n_iter_;">n_iter_: None or ndarray of shape (n_targets,)<br><br>Actual number of iterations for each target. Available only for<br>&#x27;sag&#x27; and &#x27;lsqr&#x27; solvers. Other solvers will return None.<br><br>.. versionadded:: 0.17</span></a></td><td class="fitted-att-type">NoneType</td><td>None</td></tr><tr class="default"><td class="param"><a class="param-doc-link"style="anchor-name: --doc-link-solver_;"rel="noreferrer" target="_blank" href="https://scikit-learn.org/1.9/modules/generated/sklearn.linear_model.Ridge.html#:~:text=solver_,-str">solver_<span class="param-doc-description"style="position-anchor: --doc-link-solver_;">solver_: str<br><br>The solver that was used at fit time by the computational<br>routines.<br><br>.. versionadded:: 1.5</span></a></td><td class="fitted-att-type">str</td><td>&#x27;ch...ky&#x27;</td></tr></tbody></table></details></div></div></div></div></div></div><script>/*  Authors: The scikit-learn developersSPDX-License-Identifier: BSD-3-Clause
*/function copyToClipboard(text, element) {// Get the parameter prefix from the closest toggleable contentconst toggleableContent = element.closest('.sk-toggleable__content');const paramPrefix = toggleableContent ? toggleableContent.dataset.paramPrefix : '';const fullParamName = paramPrefix ? `${paramPrefix}${text}` : text;const originalStyle = element.style;const computedStyle = window.getComputedStyle(element);const originalWidth = computedStyle.width;const originalHTML = element.innerHTML.replace('Copied!', '');navigator.clipboard.writeText(fullParamName).then(() => {element.style.width = originalWidth;element.style.color = 'green';element.innerHTML = "Copied!";setTimeout(() => {element.innerHTML = originalHTML;element.style = originalStyle;}, 2000);}).catch(err => {console.error('Failed to copy:', err);element.style.color = 'red';element.innerHTML = "Failed!";setTimeout(() => {element.innerHTML = originalHTML;element.style = originalStyle;}, 2000);});return false;
}document.querySelectorAll('.copy-paste-icon').forEach(function(element) {const toggleableContent = element.closest('.sk-toggleable__content');const paramPrefix = toggleableContent ? toggleableContent.dataset.paramPrefix : '';const parent = element.parentElement;if (!parent || !parent.nextElementSibling) {console.warn('Expected copy-paste icon is missing from the DOM structure');return;}const paramName = element.parentElement.nextElementSibling.textContent.trim().split(' ')[0];const fullParamName = paramPrefix ? `${paramPrefix}${paramName}` : paramName;element.setAttribute('title', fullParamName);
});/*** Copy the list of feature names formatted as a Python list.** @param {HTMLElement} element - The copy button inside a `.features` block; its siblings*   contain a `details` element and a table containing feature named.* @returns {boolean} Always returns `false` so callers can prevent the default click behavior.*/
function copyFeatureNamesToClipboard(element) {var detailsElem = element.closest('.features').querySelector('details');var wasOpen = detailsElem.open;detailsElem.open = true;var content = element.closest('.features').querySelector('tbody').innerText.trim();if (!wasOpen) detailsElem.open = false;const rows = content.split('\n').map(row => `    "${row}"`);const formattedText = `[\n${rows.join(',\n')},\n]`;const originalHTML = element.innerHTML.replace('✔', '');const originalStyle = element.style;const copyMark = document.createElement('span');copyMark.innerHTML = '✔';copyMark.style.color = 'blue';copyMark.style.fontSize = '1em';navigator.clipboard.writeText(formattedText).then(() => {element.style.display = 'none';element.parentElement.appendChild(copyMark);setTimeout(() => {copyMark.remove();element.innerHTML = originalHTML;element.style = originalStyle;}, 1000);}).catch(err => {console.error('Failed to copy:', err);element.style.color = 'orange';element.innerHTML = "Failed!";setTimeout(() => {element.innerHTML = originalHTML;element.style = originalStyle;}, 1000);});return false;
}
/*** Adapted from Skrub* https://github.com/skrub-data/skrub/blob/403466d1d5d4dc76a7ef569b3f8228db59a31dc3/skrub/_reporting/_data/templates/report.js#L789* @returns "light" or "dark"*/
function detectTheme(element) {const body = document.querySelector('body');// Check VSCode themeconst themeKindAttr = body.getAttribute('data-vscode-theme-kind');const themeNameAttr = body.getAttribute('data-vscode-theme-name');if (themeKindAttr && themeNameAttr) {const themeKind = themeKindAttr.toLowerCase();const themeName = themeNameAttr.toLowerCase();if (themeKind.includes("dark") || themeName.includes("dark")) {return "dark";}if (themeKind.includes("light") || themeName.includes("light")) {return "light";}}// Check Jupyter themeif (body.getAttribute('data-jp-theme-light') === 'false') {return 'dark';} else if (body.getAttribute('data-jp-theme-light') === 'true') {return 'light';}// Guess based on a parent element's colorconst color = window.getComputedStyle(element.parentNode, null).getPropertyValue('color');const match = color.match(/^rgb\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)\s*$/i);if (match) {const [r, g, b] = [parseFloat(match[1]),parseFloat(match[2]),parseFloat(match[3])];// https://en.wikipedia.org/wiki/HSL_and_HSV#Lightnessconst luma = 0.299 * r + 0.587 * g + 0.114 * b;if (luma > 180) {// If the text is very bright we have a dark themereturn 'dark';}if (luma < 75) {// If the text is very dark we have a light themereturn 'light';}// Otherwise fall back to the next heuristic.}// Fallback to system preferencereturn window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}function forceTheme(elementId) {const estimatorElement = document.querySelector(`#${elementId}`);if (estimatorElement === null) {console.error(`Element with id ${elementId} not found.`);} else {const theme = detectTheme(estimatorElement);estimatorElement.classList.add(theme);}
}forceTheme('sk-container-id-1');</script></body>

## Evaluation Results

|      Metric     | Value  |
| :-------------: | :----: |
|  Test MAE (kWh) | 0.7073 |
| Test RMSE (kWh) | 1.3707 |
|  Test R2 Score  | 0.3038 |

# How to Get Started with the Model

[More Information Needed]

# Model Card Authors

This model card is written by following authors:

[More Information Needed]

# Model Card Contact

You can contact the model card authors through following channels:
[More Information Needed]

# Citation

Below you can find information related to citation.

**BibTeX:**
```
[More Information Needed]
```

# Permutation Feature Importance (Held-Out Split)

|    Feature     | Importance Mean | Importance Std |
| :------------: | :-------------: | :------------: |
|     lag_1      |      0.499      |     0.0837     |
| rolling_mean_7 |      0.0582     |     0.0406     |
|     lag_7      |      0.0168     |     0.0043     |
|  day_of_week   |      0.0001     |     0.0002     |
|     month      |     -0.0011     |     0.0006     |

# Intended uses & users

Household electricity consumption forecasting, CEA grid emissions accounting (0.716 kg CO2e/kWh), and UPERC/KERC slab billing estimates.

# Limitations

Calibrated on Meter BR28 single-household telemetry; out-of-scope for industrial grid balancing or net-metered solar households without retraining.
