package main
import("fmt";"os";"go.etcd.io/bbolt")
func main(){db,e:=bbolt.Open(os.Args[1],0400,&bbolt.Options{ReadOnly:true});if e!=nil{panic(e)};defer db.Close()
origins:=[]string{"alpine-baselayout","alpine-keys","alpine-base","apk-tools","busybox","ca-certificates","openssl","musl","pax-utils","zlib"}
e=db.View(func(tx *bbolt.Tx)error{
b:=tx.Bucket([]byte("alpine 3.25"));if b==nil{return fmt.Errorf("bucket missing")}
for _,o:=range origins{q:=b.Bucket([]byte(o));if q==nil{fmt.Printf("%s: no package advisory bucket\n",o);continue}
fmt.Printf("%s: %d advisory keys\n",o,q.Stats().KeyN)
if o=="busybox"||o=="openssl"||o=="zlib"{returnErr:=q.ForEach(func(k,v []byte)error{if v!=nil{fmt.Printf("%s\t%s\t%s\n",o,k,v)};return nil});if returnErr!=nil{return returnErr}}
};return nil});if e!=nil{panic(e)}}
