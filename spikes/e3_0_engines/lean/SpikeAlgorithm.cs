// Candidate A of the E3.0 comparison: LEAN with the same scenario as the Python candidate.
//
// "plain":   LEAN's own rules, plus only the scenario's prices, commission and slippage.
// "adapted": also our rules, as far as a LEAN algorithm can express them.
// "probe":   ignores the decisions and tries to buy at the close it has just seen.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using QuantConnect;
using QuantConnect.Algorithm;
using QuantConnect.Data;
using QuantConnect.Data.Market;
using QuantConnect.Orders;
using QuantConnect.Orders.Fees;
using QuantConnect.Orders.Slippage;
using QuantConnect.Securities;

public class SpikeAlgorithm : QCAlgorithm
{
    private JObject _scenario;
    private bool _adapted;
    private string _output;
    private decimal _slip;
    private readonly Dictionary<string, Symbol> _symbols = new();
    private readonly Dictionary<string, List<decimal>> _volumes = new();
    private readonly Dictionary<string, JObject> _orders = new();
    private readonly SortedDictionary<string, decimal> _cash = new();
    private readonly SortedDictionary<string, decimal> _equity = new();
    private readonly List<string> _log = new();
    private readonly Dictionary<int, string> _ids = new();
    private readonly Dictionary<string, (decimal Quantity, decimal Price)> _paidOut = new();

    private static string Day(DateTime time) => time.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
    private IEnumerable<JToken> Actions(string type) =>
        _scenario["actions"].Where(a => (string)a["type"] == type);

    public override void Initialize()
    {
        _scenario = JObject.Parse(File.ReadAllText(GetParameter("scenario")));
        _adapted = GetParameter("mode") == "adapted";
        _output = GetParameter("output");
        var sessions = _scenario["sessions"].Select(s => DateTime.Parse((string)s, CultureInfo.InvariantCulture)).ToList();
        SetStartDate(sessions[0]);
        SetEndDate(sessions[^1]);
        SetCash((decimal)_scenario["initial_cash"]);
        SetTimeZone(TimeZones.NewYork);
        SetBenchmark(_ => 0m);
        _slip = (decimal)_scenario["rules"]["slippage_bps"] / 10000m;
        var fee = (decimal)_scenario["rules"]["commission_per_fill"];
        foreach (var name in ((JObject)_scenario["bars"]).Properties().Select(p => p.Name))
        {
            var equity = AddEquity(name, Resolution.Daily, fillForward: !_adapted, leverage: 1m,
                dataNormalizationMode: DataNormalizationMode.Raw);
            equity.SetFeeModel(new ConstantFeeModel(fee));
            equity.SetSlippageModel(new OpenSlippage(_slip));
            equity.SetSettlementModel(new ImmediateSettlementModel());
            _symbols[name] = equity.Symbol;
            _volumes[name] = new List<decimal>();
        }
    }

    public override void OnData(Slice slice)
    {
        foreach (var split in slice.Splits.Values) _log.Add($"{Day(Time)} split {split.Symbol.Value} {split.Type} {split.SplitFactor}");
        foreach (var dividend in slice.Dividends.Values) _log.Add($"{Day(Time)} dividend {dividend.Symbol.Value} {dividend.Distribution}");
        foreach (var delisting in slice.Delistings.Values)
        {
            _log.Add($"{Day(Time)} delisting {delisting.Symbol.Value} {delisting.Type} {delisting.Price}");
        }
        if (slice.Bars.Count == 0) return;
        var today = Day(Time);
        foreach (var (name, volumes) in _volumes)
            volumes.Add(slice.Bars.TryGetValue(_symbols[name], out var bar) && !bar.IsFillForward ? bar.Volume : 0m);

        if (_adapted)
        {
            // An order is only for the next session: what the open did not fill is cancelled.
            foreach (var ticket in Transactions.GetOpenOrderTickets().ToList())
                if (Day(ticket.Time.ConvertFromUtc(TimeZone)) != today) ticket.Cancel("NO_BAR");
            // LEAN paid out the last close when the company left. Its shareholders got something else.
            foreach (var action in Actions("delisting").Where(a => (string)a["effective_on"] == today && a["amount"]?.Type != JTokenType.Null))
                if (_paidOut.TryGetValue((string)action["symbol"], out var paid))
                    Portfolio.CashBook["USD"].AddAmount(paid.Quantity * ((decimal)action["amount"] - paid.Price));
        }

        if (GetParameter("mode") == "probe")
        {
            if (today != (string)_scenario["sessions"][0]) return;
            _ids[MarketOrder(_symbols["GAPX"], 1, tag: "market").OrderId] = "market";
            _ids[MarketOnCloseOrder(_symbols["GAPX"], 1, tag: "at_close").OrderId] = "at_close";
            foreach (var id in _ids.Values) _orders[id] = new JObject { ["symbol"] = "GAPX", ["decided_on"] = today, ["status"] = "open" };
            return;
        }

        IEnumerable<JToken> decisions = _scenario["decisions"].Where(d => (string)d["after_close_of"] == today);
        // Without a price for the next open, LEAN sells and buys in the order they are sent.
        if (_adapted) decisions = decisions.OrderBy(d => (int)d["quantity"] > 0).ThenBy(d => (string)d["symbol"], StringComparer.Ordinal);
        foreach (var decision in decisions.ToList())
        {
            var name = (string)decision["symbol"];
            var quantity = (int)decision["quantity"];
            var id = (string)decision["id"];
            if (_adapted && quantity > 0)
            {
                var sessions = (int)_scenario["rules"]["volume_sessions"];
                var cap = (int)(_volumes[name].TakeLast(sessions).Sum() / sessions * (decimal)_scenario["rules"]["volume_cap"]);
                quantity = Math.Min(quantity, cap);
            }
            _orders[id] = new JObject { ["symbol"] = name, ["decided_on"] = today, ["status"] = "open" };
            var ticket = MarketOnOpenOrder(_symbols[name], quantity, tag: id);
            _ids[ticket.OrderId] = id;
            if (ticket.Status == OrderStatus.Invalid)
            {
                _orders[id]["status"] = "not_filled";
                _orders[id]["reason"] = ticket.SubmitRequest.Response.ErrorMessage;
            }
        }
        _cash[today] = Portfolio.Cash; // the fills of this session have already been booked
        _equity[today] = Portfolio.TotalPortfolioValue;
        // What an algorithm can see at this moment, asking for the whole period.
        if (today == (string)_scenario["sessions"][0])
        {
            var seen = History<TradeBar>(_symbols["GAPX"], Time, Time.AddDays(30), Resolution.Daily).Select(b => Day(b.EndTime)).ToList();
            _log.Add($"{today} asked for the next 30 days and got {seen.Count} bars, last {seen.LastOrDefault()}");
        }
    }

    public override void OnOrderEvent(OrderEvent orderEvent)
    {
        var order = Transactions.GetOrderById(orderEvent.OrderId);
        _log.Add($"{Day(Time)} {order.Symbol.Value} order '{order.Tag}' {orderEvent.Status} {orderEvent.FillQuantity} @ {orderEvent.FillPrice} {orderEvent.Message}");
        if (order.Tag == "Liquidate from delisting" && orderEvent.Status == OrderStatus.Filled)
            _paidOut[order.Symbol.Value] = (-orderEvent.FillQuantity, orderEvent.FillPrice);
        if (!_ids.TryGetValue(orderEvent.OrderId, out var id)) return;
        var row = _orders[id];
        if (orderEvent.Status == OrderStatus.Filled)
        {
            row["status"] = "filled";
            row["on"] = Day(Time);
            row["quantity"] = orderEvent.FillQuantity;
            row["price"] = orderEvent.FillPrice.ToString(CultureInfo.InvariantCulture);
        }
        else if (orderEvent.Status is OrderStatus.Invalid or OrderStatus.Canceled)
        {
            row["status"] = "not_filled";
            row["reason"] = $"{orderEvent.Status}: {orderEvent.Message} {order.Tag}";
        }
    }

    public override void OnEndOfAlgorithm()
    {
        string Text(decimal value) => value.ToString(CultureInfo.InvariantCulture);
        File.WriteAllText(_output, JsonConvert.SerializeObject(new
        {
            label = (string)_scenario["label"],
            orders = _orders,
            cash = _cash.ToDictionary(p => p.Key, p => Text(p.Value)),
            equity = _equity.ToDictionary(p => p.Key, p => Text(p.Value)),
            positions = Portfolio.Values.Where(h => h.Invested).OrderBy(h => h.Symbol.Value, StringComparer.Ordinal).ToDictionary(h => h.Symbol.Value, h => h.Quantity),
            log = _log,
        }, Formatting.Indented) + "\n");
    }

    /// <summary>On the open. LEAN's own model would take the close, which the order cannot know.</summary>
    private class OpenSlippage : ISlippageModel
    {
        private readonly decimal _slip;
        public OpenSlippage(decimal slip) { _slip = slip; }
        public decimal GetSlippageApproximation(Security asset, Order order) => asset.Open * _slip;
    }
}
