#!/bin/bash
protoc --python_out=. protobuf/messages.proto
echo "Protobuf скомпилирован!"
