### file_ops:
file read/write/edit via Rust bridge (fast, preferred over code_execution_tool for file work)
ALWAYS read before editing. Use write for NEW files, edit for EXISTING files.

1 read a file:
~~~json
{
    "thoughts": ["Reading the file first"],
    "tool_name": "file_ops",
    "tool_args": {"method": "read", "file_path": "/path/to/file.rs"}
}
~~~

2 create a NEW file:
~~~json
{
    "thoughts": ["Creating new Rust module"],
    "tool_name": "file_ops",
    "tool_args": {"method": "write", "file_path": "/path/to/new_file.rs", "content": "use serde::Serialize;\n\npub struct MyType {\n    pub name: String,\n}\n"}
}
~~~

3 edit an EXISTING file (old_string must be unique):
~~~json
{
    "thoughts": ["Adding module declaration"],
    "tool_name": "file_ops",
    "tool_args": {"method": "edit", "file_path": "/path/lib.rs", "old_string": "pub mod scraping;", "new_string": "pub mod scraping;\npub mod manufacturing;"}
}
~~~

4 find files by pattern:
~~~json
{
    "thoughts": ["Finding all Rust files"],
    "tool_name": "file_ops",
    "tool_args": {"method": "glob", "pattern": "**/*.rs", "path": "/project/src"}
}
~~~

5 search file contents:
~~~json
{
    "thoughts": ["Finding where this function is defined"],
    "tool_name": "file_ops",
    "tool_args": {"method": "grep", "pattern": "fn create_patient", "path": "/project/src"}
}
~~~

6 run shell command:
~~~json
{
    "thoughts": ["Building the project"],
    "tool_name": "file_ops",
    "tool_args": {"method": "bash", "command": "cargo build", "cwd": "/project"}
}
~~~

7 list directory:
~~~json
{
    "thoughts": ["Checking directory contents"],
    "tool_name": "file_ops",
    "tool_args": {"method": "list", "path": "/project/src", "max_depth": 2}
}
~~~
