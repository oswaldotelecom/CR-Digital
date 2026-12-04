package main
import("fmt";"os";"strings";"go.etcd.io/bbolt")
func main(){db,e:=bbolt.Open(os.Args[1],0400,&bbolt.Options{ReadOnly:true});if e!=nil{panic(e)};defer db.Close()
e=db.View(func(tx *bbolt.Tx)error{return tx.ForEach(func(n []byte,b *bbolt.Bucket)error{
s:=string(n);if strings.Contains(strings.ToLower(s),"alpine"){stats:=b.Stats();fmt.Printf("%s keys=%d buckets=%d\n",s,stats.KeyN,stats.BucketN)}
if s=="advisory" {return b.ForEach(func(k,v []byte)error{if v==nil&&strings.Contains(strings.ToLower(string(k)),"alpine"){q:=b.Bucket(k);st:=q.Stats();fmt.Printf("advisory/%s keys=%d buckets=%d\n",k,st.KeyN,st.BucketN)};return nil})}
return nil})});if e!=nil{panic(e)}}
