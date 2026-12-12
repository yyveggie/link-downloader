//go:build darwin

package main

import (
	"os"
	"path/filepath"
	"syscall"
)

// lockDir 在数据目录里的锁文件上加独占锁（flock）：同一份任务列表只能有一个引擎在用（第二个会加锁失败）。
// 进程退出时系统自动释放，不会留下“锁死”的文件。
func lockDir(dir string) (func(), error) {
	f, err := os.OpenFile(filepath.Join(dir, "engine.lock"), os.O_RDWR|os.O_CREATE, 0o600)
	if err != nil {
		return nil, err
	}
	if err := syscall.Flock(int(f.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); err != nil {
		f.Close()
		return nil, err
	}
	return func() { f.Close() }, nil
}
