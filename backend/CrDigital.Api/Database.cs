using Npgsql;
using System.Text.Json.Nodes;
using System.Diagnostics;

namespace CrDigital.Api;
public sealed class QueryCounter {
    private long total;
    public long Total => Interlocked.Read(ref total);
    public void Increment() => Interlocked.Increment(ref total);
}
public sealed class Database(NpgsqlDataSource source, QueryCounter counter) {
    private readonly Stopwatch clock=Stopwatch.StartNew();
    public int Count {get;private set;}
    public long Total => counter.Total;
    public long Milliseconds => clock.ElapsedMilliseconds;
    // Cada comando representa uma consulta efetivamente executada.
    public async Task<JsonNode?> Read(string sql, params (string Name, object? Value, NpgsqlTypes.NpgsqlDbType Type)[] args) {
        await using var cmd=source.CreateCommand(sql);
        foreach(var (name,value,type) in args)
            cmd.Parameters.AddWithValue(name,type,value??DBNull.Value);
        Count++; counter.Increment();
        var result=await cmd.ExecuteScalarAsync();
        return result is null or DBNull ? null : JsonNode.Parse((string)result);
    }
}
