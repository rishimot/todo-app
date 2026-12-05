#!/bin/bash
# dist/todo.db をリモートにバックアップする (db_backup.ps1 の Mac 版)
date=$(date +%y%m%d)
remotePath="s145053@c1x28001l:~/.backup/todo_db/todo_${date}.db"

scp /Users/ryo/develop/todo-app/dist/todo.db "$remotePath"
