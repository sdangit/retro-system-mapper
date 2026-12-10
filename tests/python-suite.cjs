// Run the Python suite under Node's coverage collector so its Node child processes
// contribute to the same browser-source report as the JavaScript unit tests.
const { execFileSync } = require("node:child_process");
const test = require("node:test");

test("Python unittest suite", () => {
  execFileSync(process.env.PYTHON, ["-m", "coverage", "run", "-m", "unittest", "discover", "-s", "tests"], {
    stdio: "inherit",
  });
});
