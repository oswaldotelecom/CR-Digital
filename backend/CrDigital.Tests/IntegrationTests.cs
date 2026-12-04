using System.Text.Json;
using Xunit;
namespace CrDigital.Tests;
public class IntegrationTests {
    // Testes reais contra API e banco original; URL explícita evita testes falsamente verdes sem serviço.
    private static readonly HttpClient Client=new(){BaseAddress=new Uri(Environment.GetEnvironmentVariable("CR_TEST_URL")??"http://127.0.0.1:3301")};
    [Theory]
    [InlineData("/health",200,"status")]
    [InlineData("/api/reunioes",200,"itens")]
    [InlineData("/api/dashboard/1",200,"snapshots")]
    [InlineData("/api/piaps",200,"itens")]
    [InlineData("/api/escalonamentos",200,"itens")]
    [InlineData("/api/reunioes/1/resumo",200,"reuniao")]
    [InlineData("/api/reunioes?nivel=N6",400,"erro")]
    [InlineData("/api/dashboard/999999",404,"erro")]
    [InlineData("/api/reunioes/999999/resumo",404,"erro")]
    [InlineData("/api/piaps?status=em%20tratativa",400,"erro")]
    [InlineData("/api/escalonamentos?nivelOrigem=N6",400,"erro")]
    [InlineData("/api/reunioes?plantaId=abc",400,"erro")]
    [InlineData("/openapi/v1.json",200,"paths")]
    [Trait("Category","Integration")]
    public async Task Endpoint(string path,int status,string key) {
        using var response=await Client.GetAsync(path);
        Assert.Equal(status,(int)response.StatusCode);
        using var doc=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        Assert.True(doc.RootElement.TryGetProperty(key,out _));
    }
}
