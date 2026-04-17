Would it be possible to quickly develop a simple IDE that integrates with the CI pipeline, GTK wave and verilator?
Build that into a binary and just go from there?
Building and running tests would then be a lot more ergonomic. Though this would take a little while. Prob something we
can ask an agent to do while we focus on something else?

Interesting stack would be tauri as a fast and tight framework to do frontend + rust backend. // https://v2.tauri.app/

IDE editor: Monaco editor: https://microsoft.github.io/monaco-editor/

Wave visualiser: GTK wave for now, eventually build one to integrate into the app.

Competitor would be something like this: https://lab.chipverify.com/

Synthesis tools: Yosys/Vivado/Quartus/Synopsys pick one: preferably free and open source...
